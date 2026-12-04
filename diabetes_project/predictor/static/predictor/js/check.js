// BMI helper on the check form: works out BMI from height (cm) and weight (kg).
// The rest of the page works without JavaScript; this only adds a shortcut.
(function () {
  const helper = document.querySelector("[data-bmi-helper]");
  const bmiInput = document.getElementById("id_bmi");
  if (!helper || !bmiInput) return;

  const height = document.getElementById("bmi-height");
  const weight = document.getElementById("bmi-weight");
  const result = helper.querySelector("[data-bmi-result]");
  const useButton = helper.querySelector("[data-bmi-use]");
  let bmi = null;

  helper.hidden = false;

  function update() {
    const metres = parseFloat(height.value) / 100;
    const kg = parseFloat(weight.value);
    const valid = metres >= 1 && metres <= 2.3 && kg >= 25 && kg <= 250;

    bmi = valid ? Math.round((kg / (metres * metres)) * 10) / 10 : null;
    result.textContent = bmi
      ? "Your BMI is " + bmi.toFixed(1) + "."
      : "Enter a height between 100 and 230 cm and a weight between 25 and 250 kg.";
    useButton.disabled = bmi === null;
  }

  height.addEventListener("input", update);
  weight.addEventListener("input", update);

  useButton.addEventListener("click", function () {
    if (bmi === null) return;
    bmiInput.value = bmi.toFixed(1);
    result.textContent = "BMI " + bmi.toFixed(1) + " added to the form.";
    helper.open = false;
    bmiInput.focus();
  });
})();
