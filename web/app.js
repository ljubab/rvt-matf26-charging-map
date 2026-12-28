// The page doesn't know where the API is: it comes from the address, ?api=http://...
const API_URL = new URLSearchParams(location.search).get("api");
const SERBIA_CENTER = [44.0165, 21.0059];

const KOSMET_OUTLINE = {
  type: "Polygon",
  coordinates: [[
    [20.68, 41.86], [20.78, 41.92], [20.75, 42.03], [20.79, 42.08], [20.89, 42.1], [21.12, 42.21],
    [21.17, 42.19], [21.22, 42.09], [21.27, 42.09], [21.32, 42.11], [21.3, 42.14], [21.38, 42.25],
    [21.44, 42.23], [21.45, 42.28], [21.51, 42.27], [21.52, 42.24], [21.58, 42.26], [21.53, 42.37],
    [21.62, 42.38], [21.62, 42.45], [21.74, 42.55], [21.73, 42.6], [21.79, 42.65], [21.75, 42.7],
    [21.66, 42.67], [21.56, 42.74], [21.39, 42.74], [21.43, 42.87], [21.27, 42.9], [21.23, 43.02],
    [21.17, 43.0], [21.14, 43.11], [20.96, 43.12], [20.84, 43.17], [20.84, 43.21], [20.89, 43.2],
    [20.81, 43.27], [20.69, 43.21], [20.59, 43.21], [20.69, 43.09], [20.64, 43.01], [20.59, 43.02],
    [20.5, 42.96], [20.54, 42.88], [20.44, 42.83], [20.28, 42.83], [20.21, 42.75], [20.06, 42.78],
    [20.01, 42.74], [20.11, 42.66], [20.08, 42.56], [20.22, 42.43], [20.24, 42.33], [20.34, 42.33],
    [20.51, 42.22], [20.63, 41.96], [20.58, 41.92], [20.59, 41.88], [20.68, 41.86],
  ]],
};

const status = document.querySelector("#status");

// The map of Serbia, with OpenStreetMap tiles. The markers go into one group, so they are easy to clear.
// maxZoom mora da postoji zbog grupisanja markera (markercluster)
const map = L.map("map", { minZoom: 6, maxZoom: 18 }).setView(SERBIA_CENTER, 7);

const loadMap = async () => {
  const response = await fetch("https://tiles.openfreemap.org/styles/liberty");
  if (!response.ok) {
    throw new Error(`Mapa: ${response.status}`);
  }
  const style = await response.json();

  const codes = ["literal", ["SRB", "XKK"]];
  const betweenThem = ["all", ["in", ["get", "adm0_l"], codes], ["in", ["get", "adm0_r"], codes]];

  const leftover = ["within", {
    type: "Polygon",
    coordinates: [[[20.7, 43.2], [20.9, 43.2], [20.9, 43.3], [20.7, 43.3], [20.7, 43.2]]],
  }];
  const borders = style.layers.find((layer) => layer.id === "boundary_2");

  const leftoverFarOut = ["all", ["<", ["zoom"], 6], ["==", ["get", "adm0_r"], "SRB"], ["!", ["has", "adm0_l"]]];
  borders.filter = ["all", borders.filter, ["!", betweenThem], ["!", leftover], ["!", leftoverFarOut]];

  const latin = ["match", ["get", "name:sr"], "Вучитрн", "Vučitrn", ["get", "name:sr-Latn"]];
  const serbianName = [
    "case",
    ["has", "name:sr-Latn"], ["concat", latin, "\n", ["get", "name:sr"]],
    ["get", "name:sr"],
  ];
  for (const layer of style.layers.filter((layer) => layer["source-layer"] === "place")) {
    layer.filter = ["all", layer.filter, ["!=", ["get", "iso_a2"], "XK"]];
    layer.layout["text-field"] = [
      "case",
      ["all", ["has", "name:sr"], ["within", KOSMET_OUTLINE]], serbianName,
      layer.layout["text-field"],
    ];
  }

  // izvor mape, traze ga licence openfreemap-a i openstreetmap-a
  L.maplibreGL({
    style,
    attribution:
      '&copy; <a href="https://openfreemap.org">OpenFreeMap</a> &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);
};
loadMap().catch((error) => console.error(error));

// markeri se grupisu u krug sa brojem kad su blizu; razdvajaju se kad se mapa uveca
const markers = L.markerClusterGroup({ showCoverageOnHover: false }).addTo(map);

// prazno, null ili polje koje ne postoji -> "N/A"
const orNA = (value) => (value === null || value === undefined || String(value).trim() === "" ? "N/A" : String(value).trim());

// the popup for one charger: naziv, adresa, grad i poštanski broj, broj priključaka, verifikovan, ID.
const popupFor = (charger) => {
  const town = orNA(charger.townName ?? charger.townRaw ?? charger.town);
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
  if (!API_URL) {
    status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
    return;
  }

  status.textContent = "Učitavanje...";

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
    console.error(error);
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  });
});

if (!API_URL) {
  status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
}

const loadAllChargers = async () => {
  if (!API_URL) {
    status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
    return;
  }

  status.textContent = "Učitavanje...";

  const response = await fetch(`${API_URL}/chargers/all`);
  if (!response.ok) {
    throw new Error(`API je vratio ${response.status}`);
  }

  showChargers(await response.json());
  map.setView(SERBIA_CENTER, 7);
};

document.querySelector("#show-all").addEventListener("click", () => {
  loadAllChargers().catch((error) => {
    console.error(error);
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  });
});

// lista gradova: puni padajucu listu gradovima u kojima ima punjaca, sa brojem punjaca
const townList = document.querySelector("#town-list");

const loadTowns = async () => {
  const response = await fetch(`${API_URL}/towns`);
  if (!response.ok) {
    throw new Error(`API je vratio ${response.status}`);
  }
  const data = await response.json();

  for (const town of data.towns) {
    const option = document.createElement("option");
    option.value = town.town;
    option.textContent = `${town.name} (${town.chargers})`;
    option.dataset.name = town.name;
    townList.append(option);
  }
};

// izbor grada iz liste radi isto sto i pretraga
townList.addEventListener("change", () => {
  if (!townList.value) {
    return;
  }
  // izabrani grad se upise i u polje za pretragu, da se vidi sta je prikazano
  document.querySelector("#town").value = townList.selectedOptions[0].dataset.name;
  loadChargers(townList.value).catch((error) => {
    console.error(error);
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  });
});

if (API_URL) {
  loadTowns().catch((error) => console.error(error));
}
