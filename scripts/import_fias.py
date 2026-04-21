"""
Конвертация ФИАС XML-файлов в CSV для импорта в PostgreSQL.

Использование:
    python3 import_fias.py --fias-dir <папка с данными ФИАС> --output <название файла вывода.csv>

"""

import csv
import sys
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET


def find_file(directory: Path, pattern: str, exclude: list[str] | None = None) -> Path:
    """Ищет файл по glob-шаблону, бросает ошибку если не найден.
    """
    matches = sorted(directory.glob(pattern))
    if exclude:
        matches = [f for f in matches if not any(e in f.name for e in exclude)]
    if not matches:
        raise FileNotFoundError(f"Файл по шаблону '{pattern}' не найден в {directory}")
    return matches[0]


def iterparse_utf8bom(path: Path):
    """Открывает XML с BOM-заголовком корректно для ElementTree.
    """
    import io
    with open(path, 'rb') as f:
        data = f.read()
    if data[:3] == b'\xef\xbb\xbf':
        data = data[3:]
    return ET.iterparse(io.BytesIO(data), events=('end',))


def load_addr_objects(fias_dir: Path) -> dict:
    """Загружает активные адресные объекты из AS_ADDR_OBJ.
    """
    objects = {}
    addr_file = find_file(fias_dir, 'AS_ADDR_OBJ_*.XML', exclude=['DIVISION', 'PARAMS'])

    for _, elem in iterparse_utf8bom(addr_file):
        if elem.tag != 'OBJECT':
            elem.clear()
            continue
        if elem.get('ISACTUAL') == '1' and elem.get('ISACTIVE') == '1':
            obj_id = int(elem.get('OBJECTID'))
            objects[obj_id] = {
                'name':elem.get('NAME', '').strip(),
                'typename':elem.get('TYPENAME', '').strip(),
                'level':int(elem.get('LEVEL', 0)),
            }
        elem.clear()
    return objects


def load_paths(fias_dir: Path, valid_ids: set) -> dict:
    """Загружает PATH-цепочки из AS_ADM_HIERARCHY для нужных объектов.
    """
    paths = {}
    hier_file = find_file(fias_dir, 'AS_ADM_HIERARCHY_*.XML')

    count = 0
    for _, elem in iterparse_utf8bom(hier_file):
        if elem.tag != 'ITEM':
            elem.clear()
            continue

        if elem.get('ISACTIVE') == '1':
            obj_id = int(elem.get('OBJECTID', 0))
            if obj_id in valid_ids:
                raw_path = elem.get('PATH', '')
                if raw_path:
                    paths[obj_id] = [int(x) for x in raw_path.split('.')]
                    count += 1

        elem.clear()
    return paths


def fmt_place(name: str, typename: str) -> str:
    """Форматирует название объекта с типом.
    """
    if not name:
        return ''
    if typename:
        sep = '' if typename.endswith('.') else '.'
        return f"{typename}{sep} {name}"
    return name


def build_address_parts(obj_id: int, objects: dict, paths: dict) -> dict:
    """Строит компоненты адреса по PATH-цепочке.
    """
    parts = {'region': '', 'district': '', 'city': '', 'street': ''}
    path  = paths.get(obj_id)
    if not path:
        return parts

    for pid in path:
        obj = objects.get(pid)
        if not obj:
            continue

        level = obj['level']
        formatted = fmt_place(obj['name'], obj['typename'])

        if level == 8:
            parts['street'] = formatted
        elif level in (5, 6):
            if not parts['city']:
                parts['city'] = formatted
        elif level == 7:
            if not parts['city']:
                parts['city'] = formatted
        elif level in (2, 3, 4):
            if not parts['district']:
                parts['district'] = formatted
        elif level == 1:
            parts['region'] = formatted

    return parts


def convert(fias_dir: Path, output_path: Path) -> None:
    """Читает ФИАС XML, строит полные адреса с домами и записывает в CSV.
    """
    objects = load_addr_objects(fias_dir)
    valid_ids = set(objects.keys())
    paths = load_paths(fias_dir, valid_ids)

    streets = {k: v for k, v in objects.items() if v['level'] == 8}
    street_ids = set(streets.keys())

    # Загружаем дома только если AS_HOUSES есть
    houses_raw = _load_houses_via_hierarchy(fias_dir, street_ids)
    written = 0
    skipped = 0

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['region', 'district', 'city', 'street', 'house', 'full_address'])

        for i, obj_id in enumerate(streets):
            parts = build_address_parts(obj_id, objects, paths)

            if not parts['street']:
                skipped += 1
                continue

            base_components = [parts['region'], parts['district'], parts['city'], parts['street']]
            base_address    = ', '.join(c for c in base_components if c)

            if not base_address:
                skipped += 1
                continue

            house_list = houses_raw.get(obj_id, [])

            if house_list:
                for house_label in house_list:
                    full_address = base_address + ', ' + house_label
                    writer.writerow([
                        parts['region'],
                        parts['district'],
                        parts['city'],
                        parts['street'],
                        house_label,
                        full_address,
                    ])
                    written += 1
            else:
                # Улица без домов - пишем строку без номера дома
                writer.writerow([
                    parts['region'],
                    parts['district'],
                    parts['city'],
                    parts['street'],
                    '',
                    base_address,
                ])
                written += 1


def _load_houses_via_hierarchy(fias_dir: Path, street_ids: set) -> dict:
    """Загружает дома, связывая их с улицами через ADM_HIERARCHY.
    """
    try:
        houses_file = find_file(fias_dir, 'AS_HOUSES_*.XML', exclude=['PARAMS'])
    except FileNotFoundError:
        return {}

    #house_objectid в housenum
    house_labels: dict[int, str] = {}
    for _, elem in iterparse_utf8bom(houses_file):
        if elem.tag != 'HOUSE':
            elem.clear()
            continue

        if elem.get('ISACTUAL') == '1' and elem.get('ISACTIVE') == '1':
            house_obj_id = elem.get('OBJECTID')
            housenum = elem.get('HOUSENUM', '').strip()
            addnum1 = elem.get('ADDNUM1', '').strip()

            if house_obj_id and housenum:
                label = housenum
                if addnum1:
                    label += f'/{addnum1}'
                house_labels[int(house_obj_id)] = label

        elem.clear()

    if not house_labels:
        return {}

    #ADM_HIERARCHY - связываем дом с улицей
    hier_file = find_file(fias_dir, 'AS_ADM_HIERARCHY_*.XML')

    house_ids = set(house_labels.keys())
    street_houses: dict[int, list[str]] = {}
    linked = 0

    for _, elem in iterparse_utf8bom(hier_file):
        if elem.tag != 'ITEM':
            elem.clear()
            continue

        if elem.get('ISACTIVE') == '1':
            obj_id = int(elem.get('OBJECTID', 0))
            if obj_id in house_ids:
                raw_path = elem.get('PATH', '')
                if raw_path:
                    parts = [int(x) for x in raw_path.split('.')]
                    if len(parts) >= 2:
                        parent_id = parts[-2]
                        if parent_id in street_ids:
                            street_houses.setdefault(parent_id, []).append(house_labels[obj_id])
                            linked += 1

        elem.clear()
    return street_houses


def main() -> None:
    """Точка входа."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--fias-dir', default='fias_dir')
    parser.add_argument('--output', default='fias.csv')
    args = parser.parse_args()

    fias_dir = Path(args.fias_dir)
    output_path = Path(args.output)

    if not fias_dir.exists():
        sys.exit(1)

    convert(fias_dir, output_path)


if __name__ == '__main__':
    main()
