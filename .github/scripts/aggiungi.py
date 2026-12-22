"""Legge il modulo "Nuova partita" e aggiunge la riga a partite.json."""
import json, os, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo

GIOCATORI = ["Alessandro Scoccianti", "Gabriele Polonio", "Gianluca Tagliaferri",
             "Lorenzo Farina", "Pierfrancesco Vaiardi"]

def leggi(testo):
    campi = dict(re.findall(r"### (.+?)\s*\n+(.*?)(?=\n### |\Z)", testo.replace("\r", ""), re.S))
    campi = {k.strip(): v.strip() for k, v in campi.items()}
    tipo = campi.get("Tipo", "").lower()
    if tipo not in ("ranked", "amichevole"):
        raise ValueError("Scegli Ranked o Amichevole.")
    try:
        g = datetime.strptime(campi.get("Data", ""), "%d/%m/%Y").date()
    except ValueError:
        raise ValueError("La data va scritta come gg/mm/aaaa, per esempio 19/12/2026.")
    if g > datetime.now(ZoneInfo("Europe/Rome")).date():
        raise ValueError("La data è nel futuro.")
    a, b = campi.get("Giocatore 1"), campi.get("Giocatore 2")
    if a not in GIOCATORI or b not in GIOCATORI:
        raise ValueError("Giocatore non riconosciuto.")
    if a == b:
        raise ValueError("I due giocatori devono essere diversi.")
    p = campi.get("Punteggio", "")
    if not re.fullmatch(r"\d{1,2}-\d{1,2}([\s,]+\d{1,2}-\d{1,2}){0,2}", p):
        raise ValueError("Il punteggio va scritto così: 6-4 3-6 7-5 (da uno a tre set).")
    sets = [[int(x), int(y)] for x, y in re.findall(r"(\d+)-(\d+)", p)]
    # Le amichevoli hanno punteggio libero (set interrotti, un set pari...)
    if tipo == "ranked":
        for x, y in sets:
            hi, lo = max(x, y), min(x, y)
            if not ((hi == 6 and lo <= 4) or (hi == 7 and lo in (5, 6))):
                raise ValueError(f"{x}-{y} non è un set valido.")
        v = [x > y for x, y in sets]
        if len(v) == 2 and v[0] != v[1]:
            raise ValueError("Un set pari: manca il terzo.")
        if len(v) == 3 and v[0] == v[1]:
            raise ValueError("Dopo due set vinti dallo stesso giocatore la partita è finita.")
    return {"tipo": tipo, "data": g.isoformat(), "a": a, "b": b, "set": sets}

def main():
    try:
        with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
            nuova = leggi(json.load(f)["issue"]["body"] or "")
        with open("partite.json", encoding="utf-8") as f:
            partite = json.load(f)
        if nuova in partite:
            raise ValueError("Questa partita c'è già.")
        partite.append(nuova)
        partite.sort(key=lambda m: m["data"])
        with open("partite.json", "w", encoding="utf-8") as f:
            f.write("[\n" + ",\n".join(json.dumps(m, ensure_ascii=False) for m in partite) + "\n]\n")
        msg, ok = "Partita aggiunta. Il sito si aggiorna tra circa un minuto.", True
    except ValueError as e:
        msg, ok = f"Partita non aggiunta. {e} Apri un nuovo modulo con i dati corretti.", False
    with open("esito.txt", "w", encoding="utf-8") as f:
        f.write(msg)
    print(msg)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
