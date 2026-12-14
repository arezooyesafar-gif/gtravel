(() => {
    const results = document.querySelector('[data-nowruz-endpoint]');
    if (!results) return;
    const sidebar = document.getElementById('sidebar');
    const status = document.getElementById('nowruz-filter-status');
    let activeRequest;

    window.destinationPriceFilterActive = false;
    window.requestDestinationTourResults = async function (container, settings) {
        activeRequest?.abort();
        const controller = new AbortController();
        activeRequest = controller;
        const url = new URL(container.dataset.nowruzEndpoint, location.href);
        for (const [name, value] of Object.entries(settings.data)) {
            if (value !== undefined && value !== null) url.searchParams.set(name, value);
        }
        try {
            container.setAttribute('aria-busy', 'true');
            status.textContent = 'در حال دریافت تورها…';
            const response = await fetch(url, {signal: controller.signal});
            if (!response.ok) throw new Error('Tour results request failed');
            const html = await response.text();
            if (controller.signal.aborted) return;
            container.innerHTML = html;
            status.textContent = '';
            settings.success?.();
        } catch (error) {
            if (controller.signal.aborted) return;
            status.textContent = 'دریافت تورها انجام نشد. دوباره تلاش کنید.';
        } finally {
            if (activeRequest === controller) container.removeAttribute('aria-busy');
        }
    };

    function checked(name, property) {
        return JSON.stringify([...sidebar.querySelectorAll('input[name="' + name + '"]:checked')]
            .map(input => input.dataset[property]));
    }

    window.SidebarFilter = function (changedPriceSlider, _departure, page) {
        if (changedPriceSlider) window.destinationPriceFilterActive = true;
        const priceActive = window.destinationPriceFilterActive;
        window.requestDestinationTourResults(results, {
            data: {
                nowruz: 1,
                page: page || 1,
                sort: window.currentSort,
                direction: window.currentSortDir === -1 ? 'desc' : 'asc',
                selectedCountry: checked('country-checkbox', 'ctryId'),
                selectedCity: checked('city-checkbox', 'cityId'),
                hotelRate: checked('hotel-rate', 'rate'),
                airlines: checked('airline-checkbox', 'airline'),
                dayCount: sidebar.querySelector('#day-Count').value,
                fromPrice: priceActive ? sidebar.querySelector('#fromSlider').value : '',
                toPrice: priceActive ? sidebar.querySelector('#toSlider').value : '',
            },
            success() { sidebar.classList.remove('fixed_pos'); },
        });
    };

    window.setSort = function (button) {
        const sort = button.dataset.sort;
        window.currentSortDir = window.currentSort === sort ? -window.currentSortDir : 1;
        window.currentSort = sort;
        document.querySelectorAll('.sort-btn[data-sort]').forEach(option => {
            option.classList.toggle('active', option === button);
            option.querySelector('.sort-dir-icon')?.classList.toggle('flip', option === button && window.currentSortDir === -1);
        });
        window.SidebarFilter();
    };
})();
