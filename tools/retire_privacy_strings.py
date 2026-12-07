# -*- coding: utf-8 -*-
"""One-off: retire the removed privacy-note string and add the new date line."""

import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["ar", "de", "es", "fr", "it", "ja", "ko", "nl", "pt"]

DECEMBER = {
    "ar": "آخر تحديث: ديسمبر 2026",
    "de": "Letzte Aktualisierung: Dezember 2026",
    "es": "Última actualización: diciembre de 2026",
    "fr": "Dernière mise à jour : décembre 2026",
    "it": "Ultimo aggiornamento: dicembre 2026",
    "ja": "最終更新日: 2026 年 12 月",
    "ko": "마지막 업데이트: 2026년 12월",
    "nl": "Laatst bijgewerkt: december 2026",
    "pt": "Última atualização: dezembro de 2026",
}

for lang in LANGS:
    path = os.path.join(ROOT, "i18n", lang + ".json")
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    dropped = [k for k in data if "not a substitute for legal advice" in k]
    for key in dropped + ["Last updated: August 2026"]:
        data.pop(key, None)
    data["Last updated: December 2026"] = DECEMBER[lang]
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(lang, "dropped", len(dropped), "note key(s)")
