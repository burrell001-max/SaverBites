# -*- coding: utf-8 -*-
"""Add the header / form / ad strings to every translation dictionary.

The pre-render step translates English source text by looking each string up in
i18n/<lang>.json, so any new UI string must exist there in all nine languages.
Only missing keys are added; existing translations are never overwritten.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LANGS = ["es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]

# English source string -> translation per language.
STRINGS = {
    "Tools": {
        "es": "Herramientas", "fr": "Outils", "de": "Werkzeuge", "pt": "Ferramentas",
        "it": "Strumenti", "nl": "Hulpmiddelen", "ja": "ツール", "ko": "도구",
        "ar": "الأدوات",
    },
    "Recipes": {
        "es": "Recetas", "fr": "Recettes", "de": "Rezepte", "pt": "Receitas",
        "it": "Ricette", "nl": "Recepten", "ja": "レシピ", "ko": "레시피",
        "ar": "وصفات",
    },
    "Categories": {
        "es": "Categorías", "fr": "Catégories", "de": "Kategorien", "pt": "Categorias",
        "it": "Categorie", "nl": "Categorieën", "ja": "カテゴリー", "ko": "카테고리",
        "ar": "الفئات",
    },
    "Recipes & Guides": {
        "es": "Recetas y guías", "fr": "Recettes et guides", "de": "Rezepte & Ratgeber",
        "pt": "Receitas e guias", "it": "Ricette e guide", "nl": "Recepten & gidsen",
        "ja": "レシピとガイド", "ko": "레시피와 가이드", "ar": "الوصفات والأدلة",
    },
    "Site": {
        "es": "Sitio", "fr": "Site", "de": "Website", "pt": "Site", "it": "Sito",
        "nl": "Site", "ja": "サイト", "ko": "사이트", "ar": "الموقع",
    },
    "Menu": {
        "es": "Menú", "fr": "Menu", "de": "Menü", "pt": "Menu", "it": "Menu",
        "nl": "Menu", "ja": "メニュー", "ko": "메뉴", "ar": "القائمة",
    },
    "Guides": {
        "es": "Guías", "fr": "Guides", "de": "Ratgeber", "pt": "Guias", "it": "Guide",
        "nl": "Gidsen", "ja": "ガイド", "ko": "가이드", "ar": "أدلة",
    },
    "Terms": {
        "es": "Términos", "fr": "Conditions", "de": "AGB", "pt": "Termos",
        "it": "Termini", "nl": "Voorwaarden", "ja": "利用規約", "ko": "이용약관",
        "ar": "الشروط",
    },
    "Advertisement": {
        "es": "Publicidad", "fr": "Publicité", "de": "Werbung", "pt": "Publicidade",
        "it": "Pubblicità", "nl": "Advertentie", "ja": "広告", "ko": "광고",
        "ar": "إعلان",
    },
    "Sending opens your email app with this message filled in.": {
        "es": "Al enviar se abre tu aplicación de correo con el mensaje ya escrito.",
        "fr": "L'envoi ouvre votre application de messagerie avec le message déjà rédigé.",
        "de": "Beim Senden öffnet sich deine E-Mail-App mit der fertigen Nachricht.",
        "pt": "Ao enviar, abre-se o seu aplicativo de e-mail com a mensagem já escrita.",
        "it": "Inviando si apre la tua app di posta con il messaggio già compilato.",
        "nl": "Bij verzenden opent je e-mailapp met het bericht al ingevuld.",
        "ja": "送信すると、メッセージが入力されたメールアプリが開きます。",
        "ko": "보내기를 누르면 메시지가 채워진 이메일 앱이 열립니다.",
        "ar": "عند الإرسال يُفتح تطبيق البريد لديك والرسالة مكتوبة بالفعل.",
    },
    "Site Map": {
        "es": "Mapa del sitio", "fr": "Plan du site", "de": "Sitemap",
        "pt": "Mapa do site", "it": "Mappa del sito", "nl": "Sitemap",
        "ja": "サイトマップ", "ko": "사이트맵", "ar": "خريطة الموقع",
    },
    "Published": {
        "es": "Publicado", "fr": "Publié", "de": "Veröffentlicht", "pt": "Publicado",
        "it": "Pubblicato", "nl": "Gepubliceerd", "ja": "公開日", "ko": "게시일",
        "ar": "نُشر",
    },
}


def main():
    added = 0
    for lang in LANGS:
        path = os.path.join(ROOT, "i18n", lang + ".json")
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        changed = 0
        for english, table in STRINGS.items():
            value = table[lang]
            if not data.get(english):
                data[english] = value
                changed += 1
        if changed:
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
        print("%s: added %d keys" % (lang, changed))
        added += changed
    print("total keys added:", added)


if __name__ == "__main__":
    main()
