document.addEventListener('DOMContentLoaded', () => {
    const imageUploadArea = document.getElementById('drop-zone')
    const uploaded_file = document.getElementById('file-input')
    const fileExtensionMatch = /\.(jpg|jpeg|png)$/i

    console.log(document, imageUploadArea, uploaded_file)
    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    imageUploadArea.addEventListener('dragover', preventDefaults);
    imageUploadArea.addEventListener('dragenter', preventDefaults);
    imageUploadArea.addEventListener('dragleave', preventDefaults);
    imageUploadArea.addEventListener('drop',handleFileDrop);

    imageUploadArea.addEventListener('dragover', () => {
        imageUploadArea.classList.add('drag-over');
    });

    imageUploadArea.addEventListener('dragleave', () => {
        imageUploadArea.classList.remove('drag-over');
    });

    function handleFileDrop(e) {
        e.preventDefault()
        const file = e.dataTransfer.files
        if (file.length && fileExtensionMatch.test(file[0].name)) {
            uploaded_file.files = file 
        }
    }
})