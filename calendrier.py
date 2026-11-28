#!/usr/bin/env python3
"""
Génère calendar.png (Kindle Voyage, 1072x1448, gris 8 bits) à partir d'un agenda iCal.
Le lien de l'agenda est lu dans la variable d'environnement ICAL_URL (secret GitHub).
Test local sans agenda :  python3 calendrier.py --demo
"""
import os
import sys
import datetime as dt
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1072, 1448
OUTPUT = "calendar.png"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]


AGENTS = [
    "iOS/17.0 (21A329) dataaccessd/1.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "python-requests",
]


def download(url):
    """Essaie https puis http, avec plusieurs User-Agent ; affiche chaque tentative."""
    import requests
    rest = url.split("://", 1)[-1]
    for scheme in ("https://", "http://"):
        for ua in AGENTS:
            try:
                r = requests.get(scheme + rest, timeout=30,
                                 headers={"User-Agent": ua, "Accept": "text/calendar,*/*"})
            except requests.RequestException as e:
                print(f"  {scheme} | {ua[:20]} -> erreur {e}")
                continue
            print(f"  {scheme} | {ua[:20]} -> {r.status_code}, {len(r.content)} octets")
            if r.ok and b"BEGIN:VCALENDAR" in r.content[:200]:
                return r.content
    raise SystemExit("Impossible de télécharger l'agenda : voir les tentatives ci-dessus.")


def fetch_events(today):
    import requests
    import icalendar
    import recurring_ical_events

    urls = [u.strip() for u in os.environ["ICAL_URL"].split(",") if u.strip()]
    start = dt.datetime.combine(today, dt.time())
    end = start + dt.timedelta(days=2)
    events = []
    for url in urls:
        cal = icalendar.Calendar.from_ical(download(url))
        for ev in recurring_ical_events.of(cal).between(start, end):
            s = ev.get("DTSTART").dt
            all_day = not isinstance(s, dt.datetime)
            if all_day:
                when = dt.datetime.combine(s, dt.time())
            else:
                when = s.astimezone().replace(tzinfo=None) if s.tzinfo else s
            # un événement d'une journée entière qui a commencé avant aujourd'hui
            if when.date() < today:
                when = dt.datetime.combine(today, dt.time())
            events.append({"title": str(ev.get("SUMMARY", "(sans titre)")),
                           "start": when, "all_day": all_day})
    return sorted(events, key=lambda e: (e["start"].date(), not e["all_day"], e["start"]))


def demo_events(today):
    d = dt.datetime.combine(today, dt.time())
    return [
        {"title": "Dentiste", "start": d.replace(hour=9, minute=30), "all_day": False},
        {"title": "Café avec Alan", "start": d.replace(hour=11), "all_day": False},
        {"title": "Sortie d'école", "start": d.replace(hour=16, minute=30), "all_day": False},
        {"title": "Anniversaire de Léa", "start": d + dt.timedelta(days=1), "all_day": True},
        {"title": "Réunion d'équipe", "start": d + dt.timedelta(days=1, hours=10), "all_day": False},
    ]


def fit(draw, text, font, max_w):
    if draw.textlength(text, font=font) <= max_w:
        return text
    while len(text) > 1 and draw.textlength(text + "…", font=font) > max_w:
        text = text[:-1]
    return text.rstrip() + "…"


def render(events, today):
    img = Image.new("L", (WIDTH, HEIGHT), 255)
    draw = ImageDraw.Draw(img)
    f_big = ImageFont.truetype(FONT_BOLD, 96)
    f_head = ImageFont.truetype(FONT_BOLD, 54)
    f_time = ImageFont.truetype(FONT_BOLD, 50)
    f_text = ImageFont.truetype(FONT_REG, 50)
    f_small = ImageFont.truetype(FONT_REG, 30)

    m, y = 60, 60
    draw.text((m, y), JOURS[today.weekday()], font=f_big, fill=0)
    y += 115
    draw.text((m, y), f"{today.day} {MOIS[today.month - 1]} {today.year}", font=f_head, fill=60)
    y += 90
    draw.line((m, y, WIDTH - m, y), fill=0, width=5)
    y += 35

    line_h, bottom, col = 80, HEIGHT - 90, 290
    for i, day in enumerate([today, today + dt.timedelta(days=1)]):
        day_events = [e for e in events if e["start"].date() == day]
        if i > 0:
            if y + 110 + line_h > bottom:
                break
            y += 30
            draw.text((m, y), f"Demain · {JOURS[day.weekday()]} {day.day}", font=f_head, fill=0)
            y += 85
        if not day_events:
            draw.text((m, y), "Rien de prévu", font=f_text, fill=100)
            y += line_h
            continue
        for e in day_events:
            if y + line_h > bottom:
                draw.text((m, y), "…", font=f_text, fill=0)
                y += line_h
                break
            t = "Journée" if e["all_day"] else e["start"].strftime("%H:%M")
            draw.text((m, y), t, font=f_time, fill=0)
            draw.text((m + col, y), fit(draw, e["title"], f_text, WIDTH - 2 * m - col),
                      font=f_text, fill=0)
            y += line_h

    stamp = "Mis à jour " + dt.datetime.now().strftime("%d/%m %H:%M")
    draw.text((m, HEIGHT - 60), stamp, font=f_small, fill=120)
    return img


def main():
    today = dt.date.today()
    events = demo_events(today) if "--demo" in sys.argv else fetch_events(today)
    render(events, today).save(OUTPUT, format="PNG")
    print(f"{OUTPUT} écrit ({len(events)} événements)")


if __name__ == "__main__":
    main()
