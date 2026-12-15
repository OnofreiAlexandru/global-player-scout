# Global Player Scout & Tactical Hub

Aplicație web full-stack containerizată pentru **scouting fotbalistic bazat pe date (18D)**, **evaluarea compatibilității tactice**, **analiza deficitelor de lot (Squad Gap Analysis)** și **generarea automată de rapoarte PDF**.

**Autor:** Onofrei Alexandru Gabriel (Grupa CEN4.S2)  
**Disciplină:** Project 3 — *Best Tools for Program Development*

---

## Arhitectură & Tehnologii Utilizate

| Strat | Tehnologii | Rol în Aplicație |
| :--- | :--- | :--- |
| **Backend & API** | Python 3.11, FastAPI, Uvicorn, Pydantic | API REST asincron, validare date, documentație automată Swagger UI |
| **Data Science & Grafice** | NumPy, Matplotlib, ReportLab | Calcul similitudine Z-Score 18D, grafice Radar 6D / Bare 18D și export PDF |
| **Persistență Date** | PostgreSQL 16, SQLAlchemy | Stocare relațională (`teams`, `players`, `player_attributes`, `tactics`, `watchlist`) |
| **Frontend** | TypeScript, Vite, Tailwind CSS | Interfață interactivă pe 4 module (Scouting, Squad Gap, Watchlist, CRUD Jucători) |
| **DevOps & CI/CD** | Docker, Docker Compose, GitHub Actions, PyTest | Orchestrare multi-container și rulare automată a testelor la fiecare `git push` |

---

## Funcționalități Principale

1. **Motor de Similitudine 18-Dimensional (Z-Score + Distanță Euclidiană):**
   * Evaluează jucătorii pe 6 categorii principale (*Pace, Shooting, Passing, Dribbling, Defending, Physical*), fiecare descompusă în câte 3 sub-atribute granulare (18 dimensiuni).
   * Include filtre avansate **„Moneyball Mode”**: grup de poziții, interval de buget (**Min – Max €M**) și interval de vârstă (**Min – Max ani**).
2. **Evaluare Tactică (Tactical Fit Scoring):**
   * Calculează scorul ponderat de potrivire pentru 4 sisteme tactice (*Possession / Tiki-Taka*, *Gegenpressing*, *Counter-Attack*, *Low Block*).
3. **Vizualizări Dinamice Generate în Python (`Matplotlib`):**
   * Grafic comparativ **Radar 6D** (profil general) și grafic **Horizontal Bar 18D** (sub-atribute detaliate), randate direct în backend și afișate în frontend.
4. **Squad Gap Analysis:**
   * Analizează nucleul selectat al unei echipe, identifică top 3 deficite statistice raportate la tactica aleasă și recomandă ținte optime de transfer.
5. **CRUD Complet & Watchlist Persistent (PostgreSQL):**
   * Adăugare și ștergere de jucători noi cu toate cele 18 sub-atribute, gestionare listă de monitorizare (*Watchlist*) cu notițe editabile de scouting și **Export Raport PDF** individual.

---

## Structura Proiectului

```text
global_player_scout/
├── .github/workflows/
│   └── ci.yml                 # Pipeline CI (PyTest backend + Vite build frontend)
├── backend/
│   ├── app/
│   │   ├── main.py            # Rute REST FastAPI & orchestrare
│   │   ├── models.py          # Modele SQLAlchemy (PostgreSQL)
│   │   ├── database.py        # Conexiune DB & sesiuni
│   │   ├── analytics.py       # Algoritmi Z-Score 18D, Tactical Fit & Squad Gap
│   │   ├── charts.py          # Generare grafice Radar & Sub-atribute (Matplotlib)
│   │   ├── pdf_export.py      # Generare rapoarte PDF (ReportLab)
│   │   └── seed.py            # Populare inițială bază de date
│   ├── tests/
│   │   └── test_analytics.py  # Teste unitare PyTest
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── main.ts            # Logică UI & randare componente
│   │   ├── api.ts             # Client HTTP către FastAPI
│   │   └── types.ts           # Interfețe TypeScript
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   └── Dockerfile
├── docker-compose.yml         # Orchestrare servicii: db, backend, frontend
└── README.md