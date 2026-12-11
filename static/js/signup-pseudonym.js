/* Pseudonym selection during registration */

(() => {

    const section = document.getElementById("signup-pseudonym");

    if (!section) {
        return;
    }

    const form = section.closest("form");

    const choices = section.querySelectorAll(
        'input[name="pseudonym_choice"]'
    );

    const candidateInput = form.querySelector(
        'input[name="pseudonym_candidate"]'
    );

    const csrfToken = form.querySelector(
        'input[name="csrfmiddlewaretoken"]'
    ).value;

    const panel = document.getElementById("signup-pseudonym-panel");
    const name = document.getElementById("signup-pseudonym-name");
    const drawButton = document.getElementById("signup-pseudonym-draw");
    const error = document.getElementById("signup-pseudonym-error");

    // Show the drawing panel only when the user chooses a pseudonym
    function updateSelection() {

        const selected = section.querySelector(
            'input[name="pseudonym_choice"]:checked'
        );

        panel.hidden = !selected || selected.value !== "now";
    }

    choices.forEach((choice) => {
        choice.addEventListener("change", updateSelection);
    });

    // Restore the previous candidate after form validation errors
    if (name.textContent.trim()) {
        drawButton.textContent = "Losuj ponownie";
    } else {
        candidateInput.value = "";
    }

    updateSelection();

    // Draw a pseudonym without reloading the registration form
    drawButton.addEventListener("click", async () => {

        drawButton.disabled = true;
        drawButton.textContent = "Losowanie...";
        error.hidden = true;

        try {

            const response = await fetch(section.dataset.drawUrl, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "Accept": "application/json"
                },
                credentials: "same-origin"
            });

            const data = await response.json();

            if (!response.ok) {
                candidateInput.value = "";
                name.textContent = "";
                name.hidden = true;

                throw new Error(
                    data.error || "Nie udało się wylosować pseudonimu."
                );
            }

            // Display the pseudonym returned by the server
            candidateInput.value = data.id;
            name.textContent = data.name;
            name.hidden = false;

        } catch (exception) {

            error.textContent =
                "Nie udało się wylosować pseudonimu. Spróbuj ponownie.";

            error.hidden = false;

        } finally {

            drawButton.disabled = false;

            drawButton.textContent = candidateInput.value
                ? "Losuj ponownie"
                : "Wylosuj pseudonim";
        }
    });

})();