# EV punjači u Srbiji

Projekat iz predmeta **Razvoj aplikacija u oblaku** (MATF, 2026/2027).

Web aplikacija koja na interaktivnoj mapi prikazuje punjače za električna vozila u Srbiji. Podaci dolaze sa
javnog servisa [Open Charge Map](https://openchargemap.org) (OCM). Aplikacija ih sama preuzima na svakih sat
vremena i čuva kod sebe, pa korisnik ne čeka OCM kad otvori stranicu.

Sve radi lokalno, na emulatoru AWS-a **[MiniStack](https://github.com/ministackorg/ministack)** u Docker-u.
Pravi AWS nalog nije potreban.

Autori: Ljubomir Banović i Boris Anđelković

![Arhitektura projekta](docs/architecture.png)

## Arhitektura

| Deo | AWS servis | Šta radi |
|---|---|---|
| `syncChargers` | Lambda + EventBridge (`rate(1 hour)`) | Preuzima sve punjače u Srbiji sa OCM-a i upisuje ih u tabelu |
| `ChargersTable` | DynamoDB | Punjači (ključ `chargerId`) + indeks `TownIndex` za pretragu po gradu |
| `GET /chargers?town=...` | API Gateway + Lambda `getChargers` | Punjači u jednom gradu (`Query` na `TownIndex`) |
| `GET /chargers/all` | API Gateway + Lambda `getAllChargers` | Svi punjači (`Scan`) |
| `GET /towns` | API Gateway + Lambda `getTowns` | Gradovi u kojima ima punjača, sa brojem punjača |
| Stranica (`web/`) | S3 bucket kao statički sajt | Mapa (Leaflet), pretraga i prikaz punjača |

Opis svih resursa je u `serverless.yml` (Serverless Framework v3). Lambde su napisane u Python-u, a stranica u
HTML-u, CSS-u i JavaScript-u.

## Šta je potrebno

- **Docker** sa Compose v2 (`docker compose version` treba da radi)
  - Windows / macOS: [Docker Desktop](https://www.docker.com/products/docker-desktop/), mora biti pokrenut
  - Linux: Docker Engine i paket `docker-compose-plugin`
- **Git**. Na Windows-u [Git for Windows](https://git-scm.com/download/win), jer se skripta za pokretanje
  pokreće iz **Git Bash**-a.
- **Chrome ili Firefox**. Adrese tipa `*.localhost` (stranica i API) Safari ne otvara.
- **Open Charge Map API ključ** (besplatan, vidi korak 2)

Node.js, npm, Python, AWS CLI i AWS nalog **nisu potrebni**: sve radi u Docker kontejnerima.

## Pokretanje, korak po korak

Sve komande se kucaju u terminalu, **iz foldera projekta**. Na Windows-u koristite **Git Bash**, a ne
PowerShell ili cmd.

### 1. Preuzimanje projekta

```sh
git clone https://github.com/ljubab/rvt-matf26-charging-map.git
cd rvt-matf26-charging-map
```

### 2. OCM API ključ

1. Registrujte se na https://openchargemap.org.
2. Otvorite https://openchargemap.org/site/profile/applications (*My Profile* → *My Apps*), kliknite
   *Register an Application* i kopirajte API ključ.
3. Napravite fajl `.env` iz šablona i upišite ključ umesto `your-key-here`:

   ```sh
   cp .env.example .env
   ```

   ```
   OCM_API_KEY=vas-kljuc
   ```

`.env` je u `.gitignore`: **ključ nikad ne ide u git**, niti u kod.

### 3. Pokretanje cele aplikacije

Docker (Docker Desktop) mora biti pokrenut. Zatim:

```sh
./run.sh
```

Skripta redom:

1. pokreće MiniStack (`localhost:4566`) i StackDeck (`localhost:4577`): `docker compose up -d`;
2. instalira npm pakete: `./bin/npm install`;
3. deploy-uje tabelu, Lambde, API i bucket: `./bin/npm run deploy`;
4. odmah jednom preuzima punjače sa OCM-a: `./bin/npm run invoke -- syncChargers` (posle toga to radi
   automatski, na svakih sat vremena);
5. postavlja stranicu u S3 bucket, sa adresom API-ja: `./bin/npm run upload -- <adresa API-ja>`.

Prvo pokretanje traje nekoliko minuta, jer se preuzimaju Docker image-i i npm paketi. Upozorenja
`deprecated` i `vulnerabilities` iz npm-a su očekivana i bezopasna (Serverless v3 je star).

### 4. Otvaranje stranice

Na kraju, `./run.sh` ispisuje red:

```
Stranica: http://chargers-web-local.s3-website.localhost:4566/index.html?api=http://<id>.execute-api.localhost:4566
```

Tu adresu otvorite u Chrome-u ili Firefox-u.

Stranica adresu API-ja čita iz `?api=...`, jer API dobija novi ID posle svakog restarta MiniStack-a. Ako
treba ponovo da je nađete:

```sh
./bin/npm run url
```

### 5. Zaustavljanje

```sh
docker compose down
```

MiniStack čuva sve **samo u memoriji**. Posle `docker compose down`, restarta računara ili Docker-a nema više
tabele, Lambdi ni stranice, pa se aplikacija ponovo podiže sa `./run.sh`.

## Šta aplikacija radi

**Minimalni zahtevi**

- **Ažurni podaci**: Lambda `syncChargers` se pokreće sama na svakih sat vremena (EventBridge) i upisuje
  najnovije punjače u DynamoDB. Stranica prikazuje već sačuvane podatke.
- **Pretraga po gradu**: ne zavisi od velikih i malih slova, viška razmaka, latinice ili ćirilice. Naziv grada
  se normalizuje isto pri upisu i pri pretrazi (`functions/towns.py`), pa „Beograd“, „  БЕОГРАД “ i
  „Belgrade“ daju isti rezultat.
- **Prikaz na mapi**: marker za svaki punjač. Klik otvara prozorčić sa nazivom, adresom, gradom i poštanskim
  brojem, brojem priključaka, da li je verifikovan i ID-jem. Podatak koji nedostaje prikazuje se kao „N/A“.
- **Broj rezultata**: „Prikazano punjača: N“.
- **Izvor podataka**: link ka Open Charge Map-u u dnu stranice.

**Proširenja**

- **Cela Srbija**: dugme koje prikazuje sve punjače odjednom (`GET /chargers/all`, `Scan` cele tabele, što je
  u redu jer je tabela mala i pitanje je baš „sve“).
- **Grupisanje markera**: bliski punjači se prikazuju kao krug sa brojem, koji se razdvaja kad se mapa
  uveća (Leaflet.markercluster).
- **Lista gradova**: padajuća lista gradova u kojima ima punjača, sa brojem punjača („Beograd (30)“)
  (`GET /towns`).
- **Bolji grad**: OCM za mnoge punjače nema grad, ili je upisano selo ili opština. Pri upisu:
  - beogradske opštine i naselja (Zemun, Čukarica, Borča...) se spajaju u Beograd, a niške u Niš;
  - punjač bez grada, ili sa selom umesto grada, dobija najbliži grad po koordinatama (haversine, do 30 km);
  - nazivi se prikazuju na srpskom, latinicom (Priština, Uroševac, Čačak, Novi Pazar...).

## Korisne komande

| Komanda | Šta radi |
|---|---|
| `./run.sh` | Podiže celu aplikaciju od nule |
| `./bin/npm run deploy` | Deploy posle izmene `serverless.yml` ili Lambdi |
| `./bin/npm run invoke -- syncChargers` | Ručno preuzimanje najnovijih podataka sa OCM-a |
| `./bin/npm run upload -- <adresa API-ja>` | Ponovno postavljanje stranice posle izmene u `web/` |
| `./bin/npm run url` | Adrese API-ja |
| `./bin/npm run logs -- <funkcija>` | Šta je Lambda ispisala, npr. `./bin/npm run logs -- getChargers` |
| `docker compose down` | Zaustavlja sve |

StackDeck, web konzola nalik AWS Console-u, je na http://localhost:4577. Tu se vide tabela, Lambde, bucket i
logovi.

## Struktura projekta

```
├── functions/
│   ├── sync_chargers.py     preuzimanje sa OCM-a i upis u tabelu (zakazano)
│   ├── get_chargers.py      GET /chargers?town=...
│   ├── get_all_chargers.py  GET /chargers/all
│   ├── get_towns.py         GET /towns
│   ├── towns.py             normalizacija naziva gradova, opštine, grad iz koordinata, srpski nazivi
│   ├── db.py                DynamoDB tabela (zajednička za sve Lambde)
│   └── responses.py         JSON odgovor za API Gateway
├── web/                     stranica: index.html, app.js, style.css
├── scripts/upload-web.js    postavljanje web/ u S3 bucket (npm run upload)
├── bin/                     node, npm i sls u Docker-u (Node ne mora da se instalira)
├── docs/                    šema arhitekture i primer odgovora OCM API-ja
├── serverless.yml           sve što se deploy-uje: Lambde, tabela, bucket, dozvole, CORS
├── docker-compose.yml       MiniStack i StackDeck
├── run.sh                   pokretanje cele aplikacije
└── .env.example             šablon za .env sa OCM API ključem
```

## Rešavanje problema

| Problem | Rešenje |
|---|---|
| `failed to connect to the docker API` / `Cannot connect to the Docker daemon` | Docker Desktop nije pokrenut (Linux: `sudo systemctl start docker`) |
| `Variables resolution errored ... env:OCM_API_KEY` | Nema `.env` fajla ili u njemu nema `OCM_API_KEY` |
| `port is already allocated` (4566 ili 4577) | Već radi drugi MiniStack (npr. sa vežbi). Zaustavite ga sa `docker compose down` u tom folderu |
| Stranica kaže „Dodaj ?api=...“ | Otvorite adresu sa `?api=...` koju ispisuje `./run.sh`, ili je sastavite iz `./bin/npm run url` |
| `blocked by CORS policy` ili `404` u konzoli browsera | Pogrešan ID API-ja u `?api=...` (MiniStack je restartovan). Uzmite novu adresu: `./bin/npm run url` |
| `This site can't be reached` za `*.localhost` | Koristite Chrome ili Firefox |
| Pretraga za neki grad vraća 0 | Na OCM-u za taj grad nema punjača, ili su podaci zastareli: `./bin/npm run invoke -- syncChargers` |

## Izvor podataka

Podaci o punjačima: [Open Charge Map](https://openchargemap.org). Mapa: [OpenFreeMap](https://openfreemap.org),
© [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.
