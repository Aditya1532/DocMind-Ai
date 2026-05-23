// Select elements
const form = document.querySelector("form");
const fileInput = document.querySelector('input[type="file"]');
const generateBtn = document.querySelector(".generate-btn");

// Show selected file name
fileInput.addEventListener("change", () => {

    if (fileInput.files.length > 0) {

        const fileName = fileInput.files[0].name;

        generateBtn.innerText = `Selected: ${fileName}`;
    }
});

// Form Submit Event
form.addEventListener("submit", (e) => {

    const projectName = document.querySelector(
        'input[name="project_name"]'
    ).value;

    // Validation
    if (projectName.trim() === "") {

        e.preventDefault();

        alert("Please enter project name!");

        return;
    }

    // Loading State
    generateBtn.innerText = "Generating Documentation...";
    generateBtn.disabled = true;

    // Add loading effect
    generateBtn.style.opacity = "0.7";
});