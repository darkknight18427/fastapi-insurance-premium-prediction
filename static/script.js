
const form = document.getElementById("prediction-form");
const predictBtn = document.getElementById("predict-btn");
const buttonText = document.getElementById("button-text");

const emptyState = document.getElementById("empty-state");
const predictionResult = document.getElementById("prediction-result");

const resultCard = document.getElementById("result-card");
const resetBtn = document.getElementById("reset-btn");

const apiStatus = document.querySelector(".api-status");


async function checkAPI() {

    try {

        const response = await fetch("/health");
        const data = await response.json();

        if (response.ok && data.model_loaded) {
            apiStatus.innerHTML =
                '<span class="status-dot"></span> API Online';
        } else {
            apiStatus.textContent = "API Unavailable";
        }

    } catch (error) {

        apiStatus.textContent = "API Offline";

    }

}


function showResult(data) {

    emptyState.hidden = true;
    predictionResult.hidden = false;

    document.getElementById("predicted-category").textContent =
        data.predicted_category;

    document.getElementById("result-bmi").textContent =
        Number(data.bmi).toFixed(2);

    document.getElementById("result-age").textContent =
        data.age_group.replace("_", " ");

    document.getElementById("result-risk").textContent =
        data.lifestyle_risk;

    document.getElementById("result-city").textContent =
        `Tier ${data.city_tier}`;

    resultCard.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
    });

}


function showError(message) {

    emptyState.hidden = false;
    predictionResult.hidden = true;

    const illustration = emptyState.querySelector(
        ".illustration-circle"
    );

    illustration.textContent = "!";

    emptyState.querySelector("h3").textContent =
        "Prediction unsuccessful";

    emptyState.querySelector("p").textContent = message;

}


function resetResult() {

    predictionResult.hidden = true;
    emptyState.hidden = false;

    const illustration = emptyState.querySelector(
        ".illustration-circle"
    );

    illustration.textContent = "✧";

    emptyState.querySelector("h3").textContent =
        "Ready when you are.";

    emptyState.querySelector("p").textContent =
        "Your prediction will appear here once you submit your information.";

}


form.addEventListener("submit", async function (event) {

    event.preventDefault();

    const formData = new FormData(form);

    const data = Object.fromEntries(formData.entries());

    data.age = Number(data.age);
    data.weight = Number(data.weight);
    data.height = Number(data.height);
    data.income_lpa = Number(data.income_lpa);
    data.smoker = data.smoker === "true";

    predictBtn.disabled = true;
    buttonText.textContent = "Generating prediction...";

    try {

        const response = await fetch("/predict", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(data)

        });

        const result = await response.json();

        if (!response.ok) {

            const errorMessage = Array.isArray(result.detail)
                ? result.detail.map(error => {
                    return `${error.loc.join(".")}: ${error.msg}`;
                }).join("; ")
                : result.detail || "Something went wrong.";

            throw new Error(errorMessage);

        }

        showResult(result);

    } catch (error) {

        showError(error.message);

    } finally {

        predictBtn.disabled = false;
        buttonText.textContent = "Generate prediction";

    }

});


resetBtn.addEventListener("click", function () {

    form.reset();
    resetResult();

    window.scrollTo({
        top: document.getElementById("predictor").offsetTop - 80,
        behavior: "smooth"
    });

});


checkAPI();
