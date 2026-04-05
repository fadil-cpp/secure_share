document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.copy-button').forEach((button) => {
        button.addEventListener('click', async () => {
            const value = button.dataset.copy;
            try {
                await navigator.clipboard.writeText(value);
                const originalLabel = button.textContent;
                button.textContent = 'Copied';
                setTimeout(() => {
                    button.textContent = originalLabel;
                }, 1400);
            } catch (error) {
                button.textContent = 'Copy failed';
            }
        });
    });
});
