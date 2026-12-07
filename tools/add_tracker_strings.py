# -*- coding: utf-8 -*-
"""One-off: adds the Price Tracker strings to every translation dictionary."""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STRINGS = {
    "Price Tracker": {
        "es": "Seguimiento de precios", "fr": "Suivi des prix", "de": "Preisverfolgung",
        "pt": "Acompanhamento de preços", "it": "Monitoraggio prezzi", "nl": "Prijsmonitor",
        "ja": "価格トラッカー", "ko": "가격 추적기", "ar": "متابعة الأسعار",
    },
    "See the ingredient prices behind every audit: Price Tracker": {
        "es": "Consulta los precios de los ingredientes que hay detrás de cada auditoría: Seguimiento de precios",
        "fr": "Voir le prix des ingrédients derrière chaque audit : Suivi des prix",
        "de": "Die Zutatenpreise hinter jedem Audit ansehen: Preisverfolgung",
        "pt": "Veja os preços dos ingredientes por trás de cada auditoria: Acompanhamento de preços",
        "it": "Guarda i prezzi degli ingredienti dietro ogni audit: Monitoraggio prezzi",
        "nl": "Bekijk de ingrediëntenprijzen achter elke audit: Prijsmonitor",
        "ja": "各監査の食材価格を見る: 価格トラッカー",
        "ko": "모든 감사에 사용된 재료 가격 보기: 가격 추적기",
        "ar": "اطّلع على أسعار المكوّنات خلف كل تدقيق: متابعة الأسعار",
    },
    "Price Tracker: every ingredient price used in our audits, the month it was checked, and the recipes that use it.": {
        "es": "Seguimiento de precios: el precio de cada ingrediente usado en nuestras auditorías, el mes en que se comprobó y las recetas que lo utilizan.",
        "fr": "Suivi des prix : le prix de chaque ingrédient utilisé dans nos audits, le mois de vérification et les recettes qui l'utilisent.",
        "de": "Preisverfolgung: jeder Zutatenpreis aus unseren Audits, der Monat der Prüfung und die Rezepte, die ihn verwenden.",
        "pt": "Acompanhamento de preços: o preço de cada ingrediente usado nas nossas auditorias, o mês em que foi verificado e as receitas que o utilizam.",
        "it": "Monitoraggio prezzi: il prezzo di ogni ingrediente usato nei nostri audit, il mese di verifica e le ricette che lo usano.",
        "nl": "Prijsmonitor: de prijs van elk ingrediënt uit onze audits, de maand waarin die is gecontroleerd en de recepten die het gebruiken.",
        "ja": "価格トラッカー: 監査で使った食材の価格、確認した月、使用しているレシピ。",
        "ko": "가격 추적기: 감사에 사용된 재료 가격, 확인한 달, 그리고 그 재료를 쓰는 레시피.",
        "ar": "متابعة الأسعار: سعر كل مكوّن مستخدم في تدقيقاتنا، وشهر التحقق، والوصفات التي تستخدمه.",
    },
}

for lang in sorted(STRINGS["Price Tracker"]):
    path = os.path.join(ROOT, "i18n", lang + ".json")
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    for english, translations in STRINGS.items():
        data[english] = translations[lang]
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(lang, "updated")
