document.addEventListener("DOMContentLoaded", () => {
    initFlashAutoHide();
    initDeleteConfirm();
    initAutoSubmitEmployeeSelector();
    initQrTokenTrim();
    initFilePreviews();
});


function initFlashAutoHide() {
    const alerts = document.querySelectorAll(".alert");

    if (!alerts.length) {
        return;
    }

    setTimeout(() => {
        alerts.forEach((alert) => {
            alert.style.transition = "opacity 0.3s ease, transform 0.3s ease";
            alert.style.opacity = "0";
            alert.style.transform = "translateY(-6px)";

            setTimeout(() => {
                alert.remove();
            }, 300);
        });
    }, 4000);
}


function initDeleteConfirm() {
    const deleteForms = document.querySelectorAll("[data-confirm]");

    deleteForms.forEach((form) => {
        form.addEventListener("submit", (event) => {
            const message = form.getAttribute("data-confirm") || "Вы уверены, что хотите выполнить это действие?";
            const isConfirmed = window.confirm(message);

            if (!isConfirmed) {
                event.preventDefault();
            }
        });
    });
}


function initAutoSubmitEmployeeSelector() {
    const employeeSelect = document.querySelector("[data-auto-submit='employee-access']");
    if (!employeeSelect) {
        return;
    }

    employeeSelect.addEventListener("change", () => {
        const employeeId = employeeSelect.value;
        if (!employeeId) {
            return;
        }

        const baseUrl = employeeSelect.dataset.url;
        if (!baseUrl) {
            return;
        }

        window.location.href = `${baseUrl}?employee_id=${encodeURIComponent(employeeId)}`;
    });
}


function initQrTokenTrim() {
    const qrInput = document.querySelector("input[name='qr_token']");
    if (!qrInput) {
        return;
    }

    qrInput.addEventListener("blur", () => {
        qrInput.value = qrInput.value.trim();
    });
}


function initFilePreviews() {
    const fileInputs = document.querySelectorAll("input[type='file'][data-preview]");

    fileInputs.forEach((fileInput) => {
        const previewKey = fileInput.dataset.preview;
        const previewImage = document.querySelector(`[data-preview-target='${previewKey}']`);
        const previewPlaceholder = document.querySelector(`[data-preview-placeholder='${previewKey}']`);

        if (!previewImage) {
            return;
        }

        fileInput.addEventListener("change", () => {
            const file = fileInput.files && fileInput.files[0];

            if (!file) {
                previewImage.src = "";
                previewImage.hidden = true;

                if (previewPlaceholder) {
                    previewPlaceholder.hidden = false;
                }
                return;
            }

            const allowedTypes = ["image/jpeg", "image/png", "image/webp"];
            if (!allowedTypes.includes(file.type)) {
                window.alert("Выберите изображение формата JPG, PNG или WEBP.");
                fileInput.value = "";
                previewImage.src = "";
                previewImage.hidden = true;

                if (previewPlaceholder) {
                    previewPlaceholder.hidden = false;
                }
                return;
            }

            const reader = new FileReader();

            reader.onload = (event) => {
                previewImage.src = event.target.result;
                previewImage.hidden = false;

                if (previewPlaceholder) {
                    previewPlaceholder.hidden = true;
                }
            };

            reader.readAsDataURL(file);
        });
    });
}
