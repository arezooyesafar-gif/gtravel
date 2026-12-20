(() => {
    const form = document.querySelector('[data-travelogue-form]');
    if (!form) return;

    const editor = form.querySelector('[data-story-editor]');
    const picker = form.querySelector('[data-photo-picker]');
    const addPhoto = form.querySelector('[data-add-photo]');
    const photoStatus = form.querySelector('[data-photo-status]');
    const summary = form.querySelector('#memory-submission-errors');
    const send = form.querySelector('[data-submit-travelogue]');
    const photos = new Map();
    const limit = Number(form.dataset.photoLimit);
    const maxBytes = Number(form.dataset.photoBytes);
    let active = editor.querySelector('textarea');
    let sending = false;

    addPhoto.hidden = false;
    form.querySelector('[data-photo-help]').hidden = false;
    if ('IntersectionObserver' in window) {
        const observer = new IntersectionObserver(([entry]) => {
            document.body.classList.toggle('travelogue-form-in-view', entry.isIntersecting);
        });
        observer.observe(form);
    }

    function resize(textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = `${textarea.scrollHeight + 2}px`;
    }

    function updatePhotos(message = '') {
        addPhoto.disabled = photos.size >= limit;
        photoStatus.textContent = message || (photos.size
            ? `${photos.size.toLocaleString('fa-IR')} عکس اضافه شد`
            : '');
    }

    editor.addEventListener('focusin', event => {
        if (event.target.matches('textarea')) active = event.target;
    });
    editor.addEventListener('input', event => {
        if (event.target.matches('textarea') && photos.size) resize(event.target);
    });
    addPhoto.addEventListener('click', () => picker.click());

    picker.addEventListener('change', () => {
        const file = picker.files[0];
        picker.value = '';
        if (!file || photos.size >= limit) return;
        if (file.size > maxBytes) {
            updatePhotos('حجم این عکس بیشتر از ۶ مگابایت است. عکس کوچک‌تری انتخاب کنید.');
            return;
        }
        if (file.type && !['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
            updatePhotos('عکس را با فرمت JPG، PNG یا WebP انتخاب کنید.');
            return;
        }

        const position = active.selectionEnd ?? active.value.length;
        const following = document.createElement('textarea');
        following.rows = 2;
        following.setAttribute('aria-label', 'ادامه متن سفرنامه');
        following.placeholder = 'ادامه خاطره‌تان را اینجا بنویسید…';
        following.value = active.value.slice(position);
        active.value = active.value.slice(0, position);

        const figure = document.createElement('figure');
        figure.className = 'travelogue-editor-photo';
        const image = document.createElement('img');
        image.alt = 'پیش‌نمایش عکس سفر';
        const preview = URL.createObjectURL(file);
        image.src = preview;
        const remove = document.createElement('button');
        remove.type = 'button';
        remove.textContent = 'حذف عکس';
        figure.append(image, remove);

        remove.addEventListener('click', () => {
            const previous = figure.previousElementSibling;
            const next = figure.nextElementSibling;
            const joiner = previous.value && next.value && !/\s$/.test(previous.value) && !/^\s/.test(next.value)
                ? '\n' : '';
            const caret = previous.value.length;
            previous.value += joiner + next.value;
            figure.remove();
            next.remove();
            photos.delete(figure);
            URL.revokeObjectURL(preview);
            updatePhotos();
            resize(previous);
            previous.focus();
            previous.setSelectionRange(caret, caret);
        });

        const previous = active;
        previous.after(figure, following);
        photos.set(figure, file);
        resize(previous);
        resize(following);
        updatePhotos();
        following.focus();
    });

    function showErrors(errors, message) {
        form.querySelectorAll('[data-errors-for]').forEach(field => field.replaceChildren());
        form.querySelectorAll('[aria-invalid]').forEach(field => field.removeAttribute('aria-invalid'));
        Object.entries(errors).forEach(([name, problems]) => {
            const field = [...form.querySelectorAll('[data-errors-for]')].find(item => item.dataset.errorsFor === name);
            if (!field) return;
            problems.forEach(problem => {
                const text = document.createElement('p');
                text.textContent = problem.message;
                field.append(text);
            });
            field.closest('.travelogue-field, .travelogue-story')
                ?.querySelectorAll('input:not([type=file]), textarea, select')
                .forEach(input => input.setAttribute('aria-invalid', 'true'));
        });
        summary.textContent = message || 'لطفاً موارد مشخص‌شده را اصلاح کنید و دوباره ارسال کنید.';
        summary.hidden = false;
        summary.focus();
    }

    form.addEventListener('submit', async event => {
        event.preventDefault();
        if (sending) return;

        const data = new FormData(form);
        const parts = [...editor.querySelectorAll('textarea')].map(part => part.value);
        if (!parts.some(part => part.trim())) {
            showErrors({Message: [{message: 'متن سفرنامه را وارد کنید.'}]});
            return;
        }
        if (parts.reduce((length, part) => length + Array.from(part).length, 0) > 10000) {
            showErrors({Message: [{message: 'متن سفرنامه حداکثر ۱۰٬۰۰۰ نویسه است.'}]});
            return;
        }
        data.set('Message', '');
        data.set('story_parts', JSON.stringify(parts));
        editor.querySelectorAll('figure').forEach(figure => data.append('story_photos', photos.get(figure)));

        summary.hidden = true;
        sending = true;
        send.disabled = true;
        send.textContent = 'در حال ارسال…';
        try {
            const response = await fetch(form.action, {
                method: 'POST',
                body: data,
                headers: {Accept: 'application/json'},
            });
            const result = await response.json();
            if (response.ok && result.message) {
                const confirmation = document.createElement('p');
                confirmation.className = 'travelogue-success';
                confirmation.setAttribute('role', 'status');
                confirmation.tabIndex = -1;
                confirmation.textContent = result.message;
                form.before(confirmation);
                form.hidden = true;
                confirmation.focus();
                return;
            }
            showErrors(result.errors || {}, result.error);
        } catch {
            showErrors({}, 'ارسال سفرنامه کامل نشد. اینترنت را بررسی کنید و دوباره بزنید. متن و عکس‌ها هنوز در فرم هستند.');
        } finally {
            sending = false;
            send.disabled = false;
            send.textContent = 'ارسال سفرنامه';
        }
    });
})();
