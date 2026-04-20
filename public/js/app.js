/**
 * Виджет автодополнения адреса.
 * Debounce-запросы к /api/search, клавиатурная навигация, подсветка совпадений.
 * Кнопка «Выбрать» подтверждает адрес через POST /api/select.
 */
(() => {
    const MIN_QUERY_LENGTH = 2;
    const DEBOUNCE_DELAY   = 300;

    const input           = document.getElementById('addressInput');
    const dropdown        = document.getElementById('dropdown');
    const spinner         = document.getElementById('spinner');
    const selectBtn       = document.getElementById('selectBtn');
    const selectedWrap    = document.getElementById('selectedWrap');
    const selectedAddress = document.getElementById('selectedAddress');

    let currentItems = [];
    let activeIndex  = -1;
    let pendingItem  = null;

    function debounce(fn, delay) {
        let timer;
        return function (...args) {
            clearTimeout(timer);
            timer = setTimeout(() => fn.apply(this, args), delay);
        };
    }

    function escapeRegExp(str) {
        return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    }

    function highlightMatch(text, query) {
        const fragment = document.createDocumentFragment();
        const regex    = new RegExp(`(${escapeRegExp(query)})`, 'gi');
        const parts    = text.split(regex);
        parts.forEach(part => {
            if (regex.test(part)) {
                const mark = document.createElement('mark');
                mark.textContent = part;
                fragment.appendChild(mark);
            } else {
                fragment.appendChild(document.createTextNode(part));
            }
            regex.lastIndex = 0;
        });
        return fragment;
    }

    function showSpinner() { spinner.classList.remove('hidden'); }
    function hideSpinner() { spinner.classList.add('hidden'); }

    function hideDropdown() {
        dropdown.classList.add('hidden');
        dropdown.innerHTML = '';
        currentItems = [];
        activeIndex  = -1;
    }

    function showDropdownMessage(text, isError = false) {
        dropdown.innerHTML = '';
        const li = document.createElement('li');
        li.className = 'dropdown-message' + (isError ? ' error' : '');
        li.textContent = text;
        dropdown.appendChild(li);
        dropdown.classList.remove('hidden');
    }

    function renderDropdown(items, query) {
        dropdown.innerHTML = '';
        activeIndex = -1;

        if (items.length === 0) {
            showDropdownMessage('Адрес не найден');
            return;
        }

        items.forEach((item, index) => {
            const li = document.createElement('li');
            li.className = 'dropdown-item';
            li.setAttribute('role', 'option');
            li.dataset.index = index;

            const streetLabel = item.street
                ? (item.house ? item.street + ', ' + item.house : item.street)
                : item.full_address;

            const streetSpan = document.createElement('span');
            streetSpan.className = 'item-street';
            streetSpan.appendChild(highlightMatch(streetLabel, query));

            const regionText = [item.region, item.city].filter(Boolean).join(', ');
            const regionSpan = document.createElement('span');
            regionSpan.className = 'item-region';
            regionSpan.textContent = regionText;

            li.appendChild(streetSpan);
            if (regionText) li.appendChild(regionSpan);

            li.addEventListener('mousedown', (e) => {
                e.preventDefault();
                selectItem(item);
            });

            dropdown.appendChild(li);
        });

        dropdown.classList.remove('hidden');
    }

    function setActiveItem(index) {
        const items = dropdown.querySelectorAll('.dropdown-item');
        if (!items.length) return;

        if (activeIndex >= 0 && activeIndex < items.length) {
            items[activeIndex].classList.remove('active');
        }

        activeIndex = Math.max(0, Math.min(index, items.length - 1));
        items[activeIndex].classList.add('active');
        items[activeIndex].scrollIntoView({ block: 'nearest' });
    }

    function selectItem(item) {
        input.value        = item.full_address;
        pendingItem        = item;
        selectBtn.disabled = false;
        hideDropdown();
        input.focus();
    }

    async function fetchAddresses(query) {
        const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    }

    async function confirmAddress(id) {
        const response = await fetch('/api/select', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id }),
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    }

    const handleInput = debounce(async () => {
        const query = input.value.trim();

        if (query.length < MIN_QUERY_LENGTH) {
            hideDropdown();
            hideSpinner();
            return;
        }

        showSpinner();

        try {
            const data = await fetchAddresses(query);
            currentItems = data.results || [];
            renderDropdown(currentItems, query);
        } catch (err) {
            showDropdownMessage('Ошибка загрузки, попробуйте снова', true);
        } finally {
            hideSpinner();
        }
    }, DEBOUNCE_DELAY);

    input.addEventListener('input', () => {
        pendingItem        = null;
        selectBtn.disabled = true;
        handleInput();
    });

    input.addEventListener('keydown', (e) => {
        if (dropdown.classList.contains('hidden')) return;

        switch (e.key) {
            case 'ArrowDown':
                e.preventDefault();
                setActiveItem(activeIndex + 1);
                break;
            case 'ArrowUp':
                e.preventDefault();
                setActiveItem(activeIndex - 1);
                break;
            case 'Enter':
                e.preventDefault();
                if (activeIndex >= 0 && currentItems[activeIndex]) {
                    selectItem(currentItems[activeIndex]);
                }
                break;
            case 'Escape':
                hideDropdown();
                break;
        }
    });

    document.addEventListener('click', (e) => {
        const wrapper = document.getElementById('searchWrapper');
        if (!wrapper.contains(e.target)) hideDropdown();
    });

    selectBtn.addEventListener('click', async () => {
        if (!pendingItem) return;

        selectBtn.disabled    = true;
        selectBtn.textContent = 'Подождите...';

        try {
            const data = await confirmAddress(pendingItem.id);
            selectedAddress.textContent = data.address.full_address;
            selectedWrap.classList.remove('hidden');
        } catch (err) {
            selectedAddress.textContent = 'Ошибка подтверждения адреса, попробуйте снова';
            selectedWrap.classList.remove('hidden');
        } finally {
            selectBtn.disabled    = false;
            selectBtn.textContent = 'Выбрать';
        }
    });
})();
