// The page doesn't know where the API is: it comes from the address, ?api=http://...
// dok api ne proradi, prikazuje lazne podatke (MOCK_DATA ispod)
const API_URL = new URLSearchParams(location.search).get("api");
const SERBIA_CENTER = [44.0165, 21.0059];

const status = document.querySelector("#status");

// The map of Serbia, with OpenStreetMap tiles. The markers go into one group, so they are easy to clear.
const map = L.map("map").setView(SERBIA_CENTER, 7);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);
const markers = L.layerGroup().addTo(map);

// lazni podaci; brise se kad api proradi
const MOCK_DATA = {
  count: 3,
  chargers: [
    {
      chargerId: "513286",
      title: "Lidl",
      addressLine1: "Иво Андрић",
      town: "novi sad",
      townRaw: "Novi Sad ",
      postcode: "21102",
      latitude: 45.236344,
      longitude: 19.826331,
      numberOfPoints: 1,
      isRecentlyVerified: true,
    },
    {
      chargerId: "200001",
      title: "Test punjač (bez poštanskog broja)",
      addressLine1: "Test adresa 1",
      town: "novi sad",
      townRaw: "Novi Sad",
      postcode: null,
      latitude: 45.2441,
      longitude: 19.8423,
      numberOfPoints: 4,
      isRecentlyVerified: false,
    },
    {
      chargerId: "200002",
      title: null,
      addressLine1: null,
      town: "novi sad",
      townRaw: null,
      latitude: 45.2551,
      longitude: 19.8089,
      isRecentlyVerified: false,
    },
  ],
};

// prazno, null ili polje koje ne postoji -> "N/A"
const orNA = (value) => (value === null || value === undefined || String(value).trim() === "" ? "N/A" : String(value).trim());


// the popup for one charger: naziv, adresa, grad i poštanski broj, broj priključaka, verifikovan, ID.
const popupFor = (charger) => {
  const town = orNA(charger.townRaw ?? charger.town);
  const postcode = orNA(charger.postcode);
  const verified =
    charger.isRecentlyVerified === true ? "da" : charger.isRecentlyVerified === false ? "ne" : "N/A";
  
  const rows = [
    ["Naziv", orNA(charger.title)],
    ["Adresa", orNA(charger.addressLine1)],
    ["Grad i poštanski broj", `${town}, ${postcode}`],
    ["Broj priključaka", orNA(charger.numberOfPoints)],
    ["Verifikovan", verified],
    ["ID punjača", orNA(charger.chargerId)],
  ];

  const popup = document.createElement("div");
  for (const [label, value] of rows) {
    const row = document.createElement("div");
    const strong = document.createElement("strong");
    
    strong.textContent = `${label}: `;
    row.append(strong, value);
    popup.append(row);
  }

  return popup;
};
 
// one marker per charger, L.marker([latitude, longitude]).bindPopup(...).addTo(markers),
const showChargers = (data) => {
  markers.clearLayers();

  const chargers = (data.chargers ?? []).filter(
    (charger) => typeof charger.latitude === "number" && typeof charger.longitude === "number"
  );

  for (const charger of chargers) {
    L.marker([charger.latitude, charger.longitude]).bindPopup(popupFor(charger)).addTo(markers);
  }

  if (chargers.length > 0) {
    map.fitBounds(chargers.map((charger) => [charger.latitude, charger.longitude]), {
      padding: [30, 30],
      maxZoom: 14,
    });
  } else {
    map.setView(SERBIA_CENTER, 7);
  }

  status.textContent = `Prikazano punjača: ${chargers.length}`;
};

// GET `${API_URL}/chargers?town=...` with fetch, then showChargers(...) with the answer
const loadChargers = async (town) => {
  if(!API_URL) {
    status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
    return;
  }
  
  status.textContent = "Učitavanje...";

  if (API_URL === "mock") {
    showChargers(MOCK_DATA);
    return;
  }

 const response = await fetch(`${API_URL}/chargers?town=${encodeURIComponent(town)}`);
  if (!response.ok) {
    throw new Error(`API je vratio ${response.status}`);
  }
  showChargers(await response.json());
};

// pretraga
document.querySelector("#search").addEventListener("submit", (event) => {
  event.preventDefault();
  loadChargers(document.querySelector("#town").value).catch((error) => {
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  });
});

if (!API_URL) {
  status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
}
