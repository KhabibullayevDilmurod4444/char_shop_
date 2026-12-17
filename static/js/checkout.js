document.addEventListener("DOMContentLoaded", () => {
  const card = document.getElementById("card_number");
  const hint = document.getElementById("card-hint");
  const form = document.getElementById("checkout-form");

  if (card) {
    card.addEventListener("input", () => {
      const digits = card.value.replace(/\D/g, "").slice(0, 16);
      card.value = digits.replace(/(\d{4})(?=\d)/g, "$1 ");
      const count = digits.length;
      if (hint) {
        hint.textContent = count === 16
          ? "Format to‘g‘ri. Demo rejim — haqiqiy to‘lov amalga oshmaydi."
          : `${count}/16 raqam kiritildi.`;
        hint.style.color = count === 16 ? "#c8ff32" : "#76838b";
      }
    });
  }

  if (form) {
    form.addEventListener("submit", (event) => {
      const digits = card ? card.value.replace(/\D/g, "") : "";
      if (digits.length !== 16) {
        event.preventDefault();
        if (hint) {
          hint.textContent = "16 ta raqam kiriting. Haqiqiy karta ma’lumotlarini ishlatmang.";
          hint.style.color = "#ff6377";
        }
        card?.focus();
      }
    });
  }

  const mapNode = document.getElementById("map");
  if (mapNode && window.L) {
    const map = L.map(mapNode).setView([41.2995, 69.2401], 11);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors'
    }).addTo(map);
    let marker;
    map.on("click", (event) => {
      const { lat, lng } = event.latlng;
      if (marker) marker.setLatLng(event.latlng);
      else marker = L.marker(event.latlng).addTo(map);
      document.getElementById("latitude").value = lat.toFixed(6);
      document.getElementById("longitude").value = lng.toFixed(6);
      const address = document.getElementById("address");
      if (address && !address.value.trim()) {
        address.value = `Xaritadagi nuqta: ${lat.toFixed(5)}, ${lng.toFixed(5)}`;
      }
    });
    setTimeout(() => map.invalidateSize(), 200);
  }
});
