
document.addEventListener("DOMContentLoaded", function () {
    const fileInput = document.querySelector('input[name="invoice"]');

    if (fileInput) {
        fileInput.addEventListener("change", function () {
            if (this.files.length > 0) {
                const file = this.files[0];
                const maxSize = 10 * 1024 * 1024;

                if (file.size > maxSize) {
                    alert("File size must not exceed 10 MB.");
                    this.value = "";
                    return;
                }

                console.log("Selected invoice:", file.name);
            }
        });
    }
});
