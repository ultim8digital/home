const pies = document.getElementById("pies");
const number = new Intl.NumberFormat(document.documentElement.lang);
function showOutput() {
  const count = pies.valueAsNumber;
  document.getElementById("pie-count").value = number.format(count);
  document.getElementById("loaf-count").value = number.format((24 - 4 * count) / 2);
}
pies.addEventListener("input", showOutput);
showOutput();
