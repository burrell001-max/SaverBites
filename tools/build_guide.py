# -*- coding: utf-8 -*-
"""Build guide.html and add its strings to every translation dictionary.

Run from the repository root, before prerender:

    python tools/build_guide.py
    python tools/nav_footer_pass.py
    python tools/prerender.py
    python tools/enhance_site.py
    python tools/audit.py

The page is written in English only; tools/prerender.py produces the other nine
languages from i18n/<lang>.json, which this script fills in.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://burrell001-max.github.io/SaverBites/"

# English string -> {lang: translation}. A string missing here would silently
# stay English on the other nine sites, so `t()` below refuses unknown text.
STRINGS = {
    "User Guide": {
        "es": "Guía de usuario", "fr": "Guide d'utilisation", "de": "Benutzerhandbuch",
        "pt": "Guia do utilizador", "it": "Guida utente", "nl": "Gebruikershandleiding",
        "ja": "ユーザーガイド", "ko": "사용자 가이드", "ar": "دليل المستخدم",
    },
    "How to Use SaverBites": {
        "es": "Cómo usar SaverBites", "fr": "Comment utiliser SaverBites",
        "de": "So funktioniert SaverBites", "pt": "Como usar o SaverBites",
        "it": "Come usare SaverBites", "nl": "Hoe je SaverBites gebruikt",
        "ja": "SaverBitesの使い方", "ko": "SaverBites 사용 방법",
        "ar": "كيف تستخدم SaverBites",
    },
    "SaverBites prices home cooking down to the gram. This page shows where every recipe, tool and guide is, and how to read the costs.": {
        "es": "SaverBites calcula el coste de cocinar en casa hasta el gramo. Esta página muestra dónde está cada receta, herramienta y guía, y cómo leer los costes.",
        "fr": "SaverBites chiffre la cuisine maison au gramme près. Cette page montre où se trouvent chaque recette, chaque outil et chaque guide, et comment lire les coûts.",
        "de": "SaverBites rechnet Hausmannskost auf das Gramm genau. Diese Seite zeigt, wo jedes Rezept, jedes Werkzeug und jeder Ratgeber liegt und wie man die Kosten liest.",
        "pt": "O SaverBites calcula o custo da comida caseira ao grama. Esta página mostra onde está cada receita, ferramenta e guia, e como ler os custos.",
        "it": "SaverBites calcola il costo della cucina casalinga al grammo. Questa pagina mostra dove si trovano ogni ricetta, strumento e guida e come leggere i costi.",
        "nl": "SaverBites rekent thuiskoken tot op de gram door. Deze pagina laat zien waar elk recept, elk hulpmiddel en elke gids staat en hoe je de kosten leest.",
        "ja": "SaverBitesは家庭料理のコストをグラム単位まで計算します。このページでは、各レシピ・ツール・ガイドの場所と、コストの読み方を説明します。",
        "ko": "SaverBites는 집밥 원가를 그램 단위까지 계산합니다. 이 페이지에서는 각 레시피와 도구, 가이드의 위치와 비용을 읽는 방법을 알려 줍니다.",
        "ar": "يحسب SaverBites تكلفة الطبخ المنزلي حتى الغرام. تعرض هذه الصفحة مكان كل وصفة وأداة ودليل، وكيفية قراءة التكاليف.",
    },
    "On this page": {
        "es": "En esta página", "fr": "Sur cette page", "de": "Auf dieser Seite",
        "pt": "Nesta página", "it": "In questa pagina", "nl": "Op deze pagina",
        "ja": "このページの内容", "ko": "이 페이지의 내용", "ar": "في هذه الصفحة",
    },
    "What SaverBites does": {
        "es": "Qué hace SaverBites", "fr": "Ce que fait SaverBites", "de": "Was SaverBites macht",
        "pt": "O que o SaverBites faz", "it": "Che cosa fa SaverBites",
        "nl": "Wat SaverBites doet", "ja": "SaverBitesでできること",
        "ko": "SaverBites가 하는 일", "ar": "ماذا يقدّم SaverBites",
    },
    "SaverBites is a budget recipe site for anyone cooking to a limit: students, families, and anyone tired of guessing what dinner costs. Every recipe is built the same way, so two dishes can be compared on price instead of guesswork.": {
        "es": "SaverBites es un sitio de recetas económicas para quien cocina con un límite: estudiantes, familias y cualquiera cansado de adivinar cuánto cuesta la cena. Todas las recetas siguen el mismo formato, así que dos platos se pueden comparar por precio y no a ojo.",
        "fr": "SaverBites est un site de recettes économiques pour tous ceux qui cuisinent avec un budget : étudiants, familles et quiconque en a assez de deviner le prix du dîner. Toutes les recettes suivent le même format, ce qui permet de comparer deux plats sur le prix plutôt qu'à l'estime.",
        "de": "SaverBites ist eine Rezeptseite für alle, die mit einem Limit kochen: Studierende, Familien und alle, die nicht mehr raten wollen, was das Abendessen kostet. Alle Rezepte sind gleich aufgebaut, sodass sich zwei Gerichte nach Preis statt nach Gefühl vergleichen lassen.",
        "pt": "O SaverBites é um site de receitas económicas para quem cozinha com um limite: estudantes, famílias e todos os que estão fartos de adivinhar quanto custa o jantar. Todas as receitas seguem o mesmo formato, por isso dois pratos podem ser comparados pelo preço e não por palpite.",
        "it": "SaverBites è un sito di ricette economiche per chi cucina con un limite: studenti, famiglie e chiunque sia stanco di indovinare quanto costa la cena. Tutte le ricette seguono lo stesso formato, così due piatti si confrontano sul prezzo e non a naso.",
        "nl": "SaverBites is een receptensite voor iedereen die met een grens kookt: studenten, gezinnen en wie het zat is te raden wat het avondeten kost. Elk recept is hetzelfde opgebouwd, zodat je twee gerechten op prijs kunt vergelijken in plaats van op gevoel.",
        "ja": "SaverBitesは、予算を決めて料理する人のための節約レシピサイトです。学生、家族、夕食の費用を見当づけるのに疲れた人に向いています。どのレシピも同じ構成なので、2つの料理を勘ではなく価格で比べられます。",
        "ko": "SaverBites는 예산을 정해 요리하는 사람을 위한 절약 레시피 사이트입니다. 학생, 가족, 저녁 한 끼 비용을 어림짐작하는 데 지친 모든 사람을 위한 곳입니다. 모든 레시피가 같은 형식이라 두 요리를 감이 아니라 가격으로 비교할 수 있습니다.",
        "ar": "SaverBites موقع وصفات اقتصادية لكل من يطبخ ضمن سقف محدّد: الطلاب والعائلات وكل من سئم تخمين تكلفة العشاء. جميع الوصفات مبنية بالطريقة نفسها، لذلك يمكن مقارنة طبقين بالسعر لا بالتقدير.",
    },
    "Start on the homepage": {
        "es": "Empieza en la página de inicio", "fr": "Commencez par la page d'accueil",
        "de": "Starten auf der Startseite", "pt": "Comece na página inicial",
        "it": "Inizia dalla home page", "nl": "Begin op de homepage",
        "ja": "ホームページから始める", "ko": "홈페이지에서 시작하기",
        "ar": "ابدأ من الصفحة الرئيسية",
    },
    "The round buttons filter the recipe grid. Tap Under $10, Pasta, One Pot, Vegetarian or Quick to narrow the list, and All Recipes to bring everything back. Filtering happens on the page, so nothing reloads.": {
        "es": "Los botones redondos filtran la cuadrícula de recetas. Toca Menos de $10, Pasta, Olla única, Vegetariano o Rápido para acortar la lista, y Todas las recetas para volver a verlo todo. El filtro se aplica en la página, así que nada se recarga.",
        "fr": "Les boutons ronds filtrent la grille de recettes. Touchez Moins de 10 $, Pâtes, Plat unique, Végétarien ou Rapide pour réduire la liste, et Toutes les recettes pour tout réafficher. Le filtre s'applique dans la page, rien ne se recharge.",
        "de": "Die runden Schaltflächen filtern das Rezeptraster. Tippe auf Unter 10 $, Pasta, Ein Topf, Vegetarisch oder Schnell, um die Liste zu verkleinern, und auf Alle Rezepte, um alles zurückzuholen. Gefiltert wird in der Seite, es lädt nichts neu.",
        "pt": "Os botões redondos filtram a grelha de receitas. Toque em Menos de $10, Massas, Panela única, Vegetariano ou Rápido para reduzir a lista, e em Todas as receitas para voltar a mostrar tudo. O filtro é aplicado na página, nada recarrega.",
        "it": "I pulsanti rotondi filtrano la griglia delle ricette. Tocca Meno di 10 $, Pasta, Pentola unica, Vegetariano o Veloce per ridurre l'elenco, e Tutte le ricette per riportare tutto. Il filtro agisce nella pagina, nulla si ricarica.",
        "nl": "De ronde knoppen filteren het receptenraster. Tik op Onder $10, Pasta, Eenpansgerecht, Vegetarisch of Snel om de lijst te verkleinen, en op Alle recepten om alles terug te halen. Filteren gebeurt in de pagina, er wordt niets herladen.",
        "ja": "丸いボタンでレシピ一覧を絞り込めます。「10ドル未満」「パスタ」「ワンポット」「ベジタリアン」「時短」で絞り込み、「すべてのレシピ」で元に戻します。絞り込みはページ内で行われ、再読み込みはありません。",
        "ko": "둥근 버튼으로 레시피 목록을 걸러냅니다. 10달러 이하, 파스타, 원팟, 채식, 빠른 요리를 눌러 목록을 줄이고, 모든 레시피를 눌러 전체를 되돌립니다. 필터는 페이지 안에서 처리되므로 새로 고침이 없습니다.",
        "ar": "الأزرار الدائرية تُرشّح شبكة الوصفات. اضغط على أقل من 10 دولارات أو المعكرونة أو الوعاء الواحد أو النباتي أو السريع لتضييق القائمة، وعلى كل الوصفات لإعادتها كاملة. يجري الترشيح داخل الصفحة دون إعادة تحميل.",
    },
    "Today's Picks shows three recipes for the current day. The set changes at midnight UTC, so tomorrow brings a different three, while reloading on the same day keeps the same ones.": {
        "es": "Selección de hoy muestra tres recetas del día. El conjunto cambia a medianoche UTC, así que mañana habrá otras tres, y recargar el mismo día mantiene las mismas.",
        "fr": "La sélection du jour affiche trois recettes du jour. L'ensemble change à minuit UTC : demain en proposera trois autres, et recharger la page le même jour conserve les mêmes.",
        "de": "Die heutige Auswahl zeigt drei Rezepte des Tages. Die Auswahl wechselt um Mitternacht UTC: Morgen kommen drei andere, ein Neuladen am selben Tag behält dieselben.",
        "pt": "A escolha de hoje mostra três receitas do dia. O conjunto muda à meia-noite UTC: amanhã traz outras três, e recarregar no mesmo dia mantém as mesmas.",
        "it": "La selezione di oggi mostra tre ricette del giorno. L'insieme cambia a mezzanotte UTC: domani ne arriveranno altre tre, mentre ricaricare lo stesso giorno mantiene le stesse.",
        "nl": "De keuze van vandaag toont drie recepten van de dag. De set wisselt om middernacht UTC: morgen komen er drie andere, en herladen op dezelfde dag houdt dezelfde.",
        "ja": "「今日のピック」にはその日の3品が表示されます。UTCの午前0時に切り替わるため、翌日は別の3品になり、同じ日に再読み込みしても同じ3品のままです。",
        "ko": "오늘의 추천에는 그날의 레시피 세 개가 나옵니다. UTC 자정에 바뀌므로 다음 날에는 다른 세 개가 나오고, 같은 날 새로 고치면 같은 레시피가 유지됩니다.",
        "ar": "يعرض «اختيارات اليوم» ثلاث وصفات لليوم الحالي. تتغيّر المجموعة عند منتصف الليل بتوقيت UTC، فتأتي غدًا ثلاث أخرى، بينما يُبقي التحديث في اليوم نفسه الوصفات ذاتها.",
    },
    "Read a recipe audit": {
        "es": "Lee una auditoría de receta", "fr": "Lire l'audit d'une recette",
        "de": "Ein Rezept-Audit lesen", "pt": "Ler a auditoria de uma receita",
        "it": "Leggere l'audit di una ricetta", "nl": "Een receptaudit lezen",
        "ja": "レシピの監査を読む", "ko": "레시피 감사 읽기",
        "ar": "اقرأ تدقيق الوصفة",
    },
    "Every recipe opens with the total cost, the cost per serving, and the prep, cook and total times.": {
        "es": "Cada receta empieza con el coste total, el coste por ración y los tiempos de preparación, cocción y total.",
        "fr": "Chaque recette commence par le coût total, le coût par portion et les temps de préparation, de cuisson et total.",
        "de": "Jedes Rezept beginnt mit den Gesamtkosten, den Kosten pro Portion und den Zeiten für Vorbereitung, Kochen und Gesamtdauer.",
        "pt": "Cada receita abre com o custo total, o custo por porção e os tempos de preparação, cozedura e total.",
        "it": "Ogni ricetta si apre con il costo totale, il costo per porzione e i tempi di preparazione, cottura e totale.",
        "nl": "Elk recept begint met de totale kosten, de kosten per portie en de tijden voor voorbereiding, koken en totaal.",
        "ja": "各レシピの冒頭には、総費用、1人分の費用、下ごしらえ・調理・合計の時間が表示されます。",
        "ko": "모든 레시피는 총비용, 1인분 비용, 준비·조리·총 시간으로 시작합니다.",
        "ar": "تبدأ كل وصفة بالتكلفة الإجمالية وتكلفة الحصة وأزمنة التحضير والطهي والزمن الكلي.",
    },
    "The Component Unit Ledger lists each ingredient with a US measure, a metric measure, the unit cost and the line total. The last two rows give the whole recipe yield and the cost per serving.": {
        "es": "El libro de costes por componente enumera cada ingrediente con su medida estadounidense, su medida métrica, el coste unitario y el total de la línea. Las dos últimas filas dan el rendimiento total y el coste por ración.",
        "fr": "Le registre des coûts unitaires liste chaque ingrédient avec sa mesure américaine, sa mesure métrique, le coût à l'unité et le total de la ligne. Les deux dernières lignes donnent le rendement total et le coût par portion.",
        "de": "Das Zutaten-Kostenledger listet jede Zutat mit US-Maß, metrischem Maß, Stückkosten und Zeilensumme. Die letzten beiden Zeilen nennen die Gesamtausbeute und die Kosten pro Portion.",
        "pt": "O registo de custos por componente lista cada ingrediente com medida americana, medida métrica, custo unitário e total da linha. As duas últimas linhas dão o rendimento total e o custo por porção.",
        "it": "Il registro dei costi per componente elenca ogni ingrediente con misura americana, misura metrica, costo unitario e totale di riga. Le ultime due righe danno la resa totale e il costo per porzione.",
        "nl": "Het kostenregister per component noemt elk ingrediënt met Amerikaanse maat, metrische maat, stukprijs en regeltotaal. De laatste twee regels geven de totale opbrengst en de kosten per portie.",
        "ja": "「材料別コスト台帳」には、各材料の米国式の分量、メートル法の分量、単価、行の合計が並びます。最下部の2行が、できあがり全体の費用と1人分の費用です。",
        "ko": "재료별 원가 장부에는 각 재료의 미국식 계량, 미터법 계량, 단가, 줄 합계가 나옵니다. 맨 아래 두 줄은 완성분 전체 비용과 1인분 비용입니다.",
        "ar": "يسرد سجل تكلفة المكوّنات كل مكوّن مع المقياس الأمريكي والمقياس المتري وتكلفة الوحدة وإجمالي السطر. ويعرض السطران الأخيران إجمالي كمية الوصفة وتكلفة الحصة.",
    },
    "The Optimization Steps are the method. Kitchen Field Notes, called Auditor's Notes on older pages, hold the tips that keep the cost down, and Related Audits link to recipes with a similar price or technique.": {
        "es": "Los pasos de optimización son el método. Las notas de cocina, llamadas notas del auditor en páginas antiguas, reúnen los trucos que bajan el coste, y las auditorías relacionadas enlazan recetas de precio o técnica parecidos.",
        "fr": "Les étapes d'optimisation sont la méthode. Les notes de cuisine, appelées notes de l'auditeur sur les pages plus anciennes, rassemblent les astuces qui font baisser le coût, et les audits associés renvoient à des recettes de prix ou de technique proches.",
        "de": "Die Optimierungsschritte sind die Zubereitung. Die Küchennotizen, auf älteren Seiten Prüfernotizen genannt, sammeln die Tipps, die Kosten senken, und verwandte Audits verlinken Rezepte mit ähnlichem Preis oder ähnlicher Technik.",
        "pt": "Os passos de otimização são o método. As notas de cozinha, chamadas notas do auditor nas páginas antigas, reúnem as dicas que baixam o custo, e as auditorias relacionadas ligam receitas de preço ou técnica parecidos.",
        "it": "I passaggi di ottimizzazione sono il metodo. Le note di cucina, chiamate note dell'auditor nelle pagine più vecchie, raccolgono i consigli che abbassano il costo, e gli audit correlati rimandano a ricette di prezzo o tecnica simili.",
        "nl": "De optimalisatiestappen zijn de methode. De keukennotities, op oudere pagina's notities van de auditor genoemd, bundelen de tips die de kosten drukken, en verwante audits linken naar recepten met een vergelijkbare prijs of techniek.",
        "ja": "「最適化の手順」が作り方です。「キッチンメモ」（古いページでは「監査人のメモ」）には費用を抑えるコツがまとまり、「関連する監査」では価格や技法が近いレシピへ移動できます。",
        "ko": "최적화 단계가 조리법입니다. 주방 메모(오래된 페이지에서는 감사자 메모)에는 비용을 낮추는 요령이 모여 있고, 관련 감사는 가격이나 방식이 비슷한 레시피로 이어집니다.",
        "ar": "خطوات التحسين هي طريقة الإعداد. أما ملاحظات المطبخ، وتُسمّى ملاحظات المدقّق في الصفحات الأقدم، فتجمع النصائح التي تخفض التكلفة، وتربط التدقيقات ذات الصلة وصفاتٍ متقاربة في السعر أو الأسلوب.",
    },
    "Find recipes and guides": {
        "es": "Encuentra recetas y guías", "fr": "Trouver des recettes et des guides",
        "de": "Rezepte und Ratgeber finden", "pt": "Encontrar receitas e guias",
        "it": "Trovare ricette e guide", "nl": "Recepten en gidsen vinden",
        "ja": "レシピとガイドを探す", "ko": "레시피와 가이드 찾기",
        "ar": "ابحث عن الوصفات والأدلة",
    },
    "The Recipes menu lists Pasta Dishes, One Pot Meals, Vegetarian, Under $10 and All Recipes. Each category page shows only that group and keeps the language you are reading.": {
        "es": "El menú Recetas incluye Platos de pasta, Platos de olla única, Vegetariano, Menos de $10 y Todas las recetas. Cada página de categoría muestra solo ese grupo y mantiene el idioma en el que estás leyendo.",
        "fr": "Le menu Recettes regroupe Pâtes, Plats uniques, Végétarien, Moins de 10 $ et Toutes les recettes. Chaque page de catégorie n'affiche que ce groupe et conserve la langue que vous lisez.",
        "de": "Das Menü Rezepte enthält Pasta, Ein-Topf-Gerichte, Vegetarisch, Unter 10 $ und Alle Rezepte. Jede Kategorieseite zeigt nur diese Gruppe und behält die Sprache, in der du liest.",
        "pt": "O menu Receitas inclui Massas, Panelas únicas, Vegetariano, Menos de $10 e Todas as receitas. Cada página de categoria mostra apenas esse grupo e mantém o idioma em que está a ler.",
        "it": "Il menu Ricette comprende Pasta, Pentola unica, Vegetariano, Meno di 10 $ e Tutte le ricette. Ogni pagina di categoria mostra solo quel gruppo e mantiene la lingua in cui stai leggendo.",
        "nl": "Het menu Recepten bevat Pasta, Eenpansgerechten, Vegetarisch, Onder $10 en Alle recepten. Elke categoriepagina toont alleen die groep en houdt de taal waarin je leest.",
        "ja": "「レシピ」メニューには、パスタ、ワンポット、ベジタリアン、10ドル未満、すべてのレシピがあります。カテゴリーページではそのグループだけが表示され、読んでいる言語が保たれます。",
        "ko": "레시피 메뉴에는 파스타, 원팟 요리, 채식, 10달러 이하, 모든 레시피가 있습니다. 각 카테고리 페이지는 해당 그룹만 보여 주고 읽고 있는 언어를 유지합니다.",
        "ar": "تضم قائمة الوصفات: أطباق المعكرونة، وأطباق الوعاء الواحد، والنباتي، وأقل من 10 دولارات، وكل الوصفات. تعرض كل صفحة فئة مجموعتها وحدها وتحافظ على اللغة التي تقرأ بها.",
    },
    "The Blog collects in-depth guides on shopping, meal planning, storage and kitchen gear. Each one shows its publish date and links back to the recipes it applies to, so a strategy leads straight to a dish.": {
        "es": "El blog reúne guías detalladas sobre compras, planificación de comidas, conservación y utensilios. Cada una muestra su fecha de publicación y enlaza a las recetas a las que se aplica, así que una estrategia lleva directo a un plato.",
        "fr": "Le blog réunit des guides détaillés sur les courses, la planification des repas, la conservation et le matériel. Chacun affiche sa date de publication et renvoie aux recettes concernées : une stratégie mène directement à un plat.",
        "de": "Der Blog enthält ausführliche Ratgeber zu Einkauf, Essensplanung, Lagerung und Küchengeräten. Jeder zeigt sein Veröffentlichungsdatum und verlinkt die passenden Rezepte, sodass eine Strategie direkt zu einem Gericht führt.",
        "pt": "O blog reúne guias detalhados sobre compras, planeamento de refeições, conservação e utensílios. Cada um mostra a data de publicação e liga às receitas a que se aplica, por isso uma estratégia leva direto a um prato.",
        "it": "Il blog raccoglie guide dettagliate su spesa, pianificazione dei pasti, conservazione e utensili. Ognuna mostra la data di pubblicazione e rimanda alle ricette a cui si applica, così una strategia porta dritta a un piatto.",
        "nl": "De blog bevat uitgebreide gidsen over boodschappen, maaltijdplanning, bewaren en keukengerei. Elk toont de publicatiedatum en linkt naar de recepten waarop het van toepassing is, zodat een strategie direct naar een gerecht leidt.",
        "ja": "ブログには、買い物、献立づくり、保存、キッチン道具についての詳しいガイドがあります。それぞれ公開日が表示され、関係するレシピへリンクしているので、戦略から料理へすぐ移れます。",
        "ko": "블로그에는 장보기, 식단 계획, 보관, 주방 도구에 관한 자세한 가이드가 있습니다. 각 글은 게시일을 표시하고 관련 레시피로 연결되므로 전략에서 요리로 바로 이어집니다.",
        "ar": "تضم المدونة أدلة مفصّلة عن التسوق وتخطيط الوجبات والتخزين وأدوات المطبخ. يُظهر كل دليل تاريخ نشره ويربط بالوصفات التي تنطبق عليها، فتنتقل من استراتيجية إلى طبق بنقرة واحدة.",
    },
    "Change the language": {
        "es": "Cambia el idioma", "fr": "Changer de langue", "de": "Sprache wechseln",
        "pt": "Mudar de idioma", "it": "Cambiare lingua", "nl": "De taal wijzigen",
        "ja": "言語を変更する", "ko": "언어 변경", "ar": "تغيير اللغة",
    },
    "The language menu in the header switches between the ten languages. The page you are reading reopens at the same place in the new language, and your choice is remembered next time.": {
        "es": "El menú de idioma de la cabecera cambia entre los diez idiomas. La página que estás leyendo se abre en el mismo punto en el nuevo idioma y tu elección se recuerda la próxima vez.",
        "fr": "Le menu de langue de l'en-tête bascule entre les dix langues. La page que vous lisez se rouvre au même endroit dans la nouvelle langue, et votre choix est mémorisé pour la prochaine visite.",
        "de": "Das Sprachmenü im Kopfbereich wechselt zwischen den zehn Sprachen. Die Seite, die du liest, öffnet sich an derselben Stelle in der neuen Sprache, und deine Wahl wird beim nächsten Besuch gemerkt.",
        "pt": "O menu de idioma no cabeçalho alterna entre os dez idiomas. A página que está a ler reabre no mesmo ponto no novo idioma, e a sua escolha fica guardada para a próxima visita.",
        "it": "Il menu della lingua nell'intestazione passa tra le dieci lingue. La pagina che stai leggendo si riapre nello stesso punto nella nuova lingua e la scelta viene ricordata alla visita successiva.",
        "nl": "Het taalmenu in de kop wisselt tussen de tien talen. De pagina die je leest opent op dezelfde plek in de nieuwe taal, en je keuze wordt de volgende keer onthouden.",
        "ja": "ヘッダーの言語メニューで10の言語を切り替えられます。読んでいるページが同じ位置のまま新しい言語で開き、選択は次回の訪問時にも記憶されます。",
        "ko": "헤더의 언어 메뉴에서 열 가지 언어를 전환합니다. 읽던 페이지가 새 언어의 같은 위치에서 열리고, 선택은 다음 방문에도 기억됩니다.",
        "ar": "تبدّل قائمة اللغة في الترويسة بين اللغات العشر. تُفتح الصفحة التي تقرأها في الموضع نفسه باللغة الجديدة، ويُحفظ اختيارك في الزيارة التالية.",
    },
    "Contact and corrections": {
        "es": "Contacto y correcciones", "fr": "Contact et corrections",
        "de": "Kontakt und Korrekturen", "pt": "Contacto e correções",
        "it": "Contatti e correzioni", "nl": "Contact en correcties",
        "ja": "お問い合わせと訂正", "ko": "문의 및 정정", "ar": "التواصل والتصحيحات",
    },
    "The contact form opens your own email app with the message already written, so nothing is sent until you press send there. Use it for recipe requests, price corrections or anything that looks wrong.": {
        "es": "El formulario de contacto abre tu propia aplicación de correo con el mensaje ya escrito, así que no se envía nada hasta que pulses enviar allí. Úsalo para pedir recetas, corregir precios o avisar de algo que no cuadra.",
        "fr": "Le formulaire de contact ouvre votre propre application de messagerie avec le message déjà rédigé : rien n'est envoyé avant que vous cliquiez sur envoyer. Servez-vous-en pour demander une recette, corriger un prix ou signaler une erreur.",
        "de": "Das Kontaktformular öffnet deine eigene E-Mail-App mit der bereits geschriebenen Nachricht; gesendet wird erst, wenn du dort auf Senden drückst. Nutze es für Rezeptwünsche, Preiskorrekturen oder alles, was falsch aussieht.",
        "pt": "O formulário de contacto abre a sua própria aplicação de e-mail com a mensagem já escrita; nada é enviado até premir enviar. Use-o para pedidos de receitas, correções de preços ou algo que pareça errado.",
        "it": "Il modulo di contatto apre la tua app di posta con il messaggio già scritto: nulla viene inviato finché non premi invia lì. Usalo per richieste di ricette, correzioni di prezzo o qualcosa che non torna.",
        "nl": "Het contactformulier opent je eigen e-mailapp met het bericht al geschreven; er wordt niets verstuurd tot je daar op verzenden drukt. Gebruik het voor receptverzoeken, prijscorrecties of iets dat niet klopt.",
        "ja": "お問い合わせフォームは、本文を入力済みの状態でお使いのメールアプリを開きます。そこで送信を押すまで何も送られません。レシピのリクエスト、価格の訂正、おかしい点の報告にご利用ください。",
        "ko": "문의 양식은 메시지를 미리 채운 채 사용자의 이메일 앱을 엽니다. 그곳에서 보내기를 누르기 전에는 아무것도 전송되지 않습니다. 레시피 요청, 가격 정정, 잘못된 부분 신고에 이용하세요.",
        "ar": "يفتح نموذج التواصل تطبيق البريد لديك والرسالة مكتوبة مسبقًا، فلا يُرسل شيء حتى تضغط إرسال هناك. استخدمه لطلب وصفة أو تصحيح سعر أو الإبلاغ عن أمر غير صحيح.",
    },
    "Questions and answers": {
        "es": "Preguntas y respuestas", "fr": "Questions et réponses",
        "de": "Fragen und Antworten", "pt": "Perguntas e respostas",
        "it": "Domande e risposte", "nl": "Vragen en antwoorden",
        "ja": "よくある質問", "ko": "자주 묻는 질문", "ar": "أسئلة وأجوبة",
    },
    "How is the cost per serving worked out?": {
        "es": "¿Cómo se calcula el coste por ración?",
        "fr": "Comment le coût par portion est-il calculé ?",
        "de": "Wie werden die Kosten pro Portion berechnet?",
        "pt": "Como é calculado o custo por porção?",
        "it": "Come si calcola il costo per porzione?",
        "nl": "Hoe worden de kosten per portie berekend?",
        "ja": "1人分の費用はどう計算していますか？",
        "ko": "1인분 비용은 어떻게 계산하나요?",
        "ar": "كيف تُحسب تكلفة الحصة؟",
    },
    "Every ingredient's line total is added up, then divided by the number of servings. Both figures are printed at the bottom of the ledger table.": {
        "es": "Se suman los totales de todos los ingredientes y se dividen entre el número de raciones. Las dos cifras aparecen al final de la tabla de costes.",
        "fr": "Les totaux de chaque ingrédient sont additionnés, puis divisés par le nombre de portions. Les deux chiffres figurent au bas du tableau des coûts.",
        "de": "Die Zeilensummen aller Zutaten werden addiert und durch die Anzahl der Portionen geteilt. Beide Zahlen stehen unten in der Kostentabelle.",
        "pt": "Somam-se os totais de todos os ingredientes e divide-se pelo número de porções. Ambos os números aparecem no fim da tabela de custos.",
        "it": "Si sommano i totali di ogni ingrediente e si divide per il numero di porzioni. Entrambi i valori sono in fondo alla tabella dei costi.",
        "nl": "De regeltotalen van alle ingrediënten worden opgeteld en gedeeld door het aantal porties. Beide cijfers staan onderaan de kostentabel.",
        "ja": "すべての材料の行の合計を足し、人数で割っています。どちらの数字もコスト表の最下部に表示されます。",
        "ko": "모든 재료의 줄 합계를 더한 뒤 인분 수로 나눕니다. 두 수치는 원가 표 맨 아래에 표시됩니다.",
        "ar": "تُجمع إجماليات أسطر كل المكوّنات ثم تُقسم على عدد الحصص. ويظهر الرقمان في أسفل جدول التكلفة.",
    },
    "Why is my total different from the one on the page?": {
        "es": "¿Por qué mi total es distinto del de la página?",
        "fr": "Pourquoi mon total diffère-t-il de celui de la page ?",
        "de": "Warum weicht meine Summe von der auf der Seite ab?",
        "pt": "Porque é que o meu total é diferente do da página?",
        "it": "Perché il mio totale è diverso da quello della pagina?",
        "nl": "Waarom wijkt mijn totaal af van dat op de pagina?",
        "ja": "表示されている合計と自分の計算が違うのはなぜですか？",
        "ko": "페이지의 합계와 제 계산이 다른 이유는 무엇인가요?",
        "ar": "لماذا يختلف مجموعي عن الرقم في الصفحة؟",
    },
    "Prices are mid-range supermarket estimates. Shopping cheaper, buying in bulk or using what is already in the cupboard usually brings your real cost down.": {
        "es": "Los precios son estimaciones de supermercado de gama media. Comprar más barato, a granel o usar lo que ya tienes en la despensa suele bajar tu coste real.",
        "fr": "Les prix sont des estimations de supermarché de gamme moyenne. Acheter moins cher, en gros ou utiliser ce qui est déjà dans le placard fait généralement baisser votre coût réel.",
        "de": "Die Preise sind Schätzungen aus Supermärkten der mittleren Preisklasse. Günstiger einkaufen, in großen Mengen kaufen oder Vorhandenes verwenden senkt die tatsächlichen Kosten meist.",
        "pt": "Os preços são estimativas de supermercado de gama média. Comprar mais barato, a granel ou usar o que já tem na despensa costuma baixar o custo real.",
        "it": "I prezzi sono stime di supermercato di fascia media. Comprare a meno, all'ingrosso o usare ciò che è già in dispensa di solito abbassa il costo reale.",
        "nl": "Prijzen zijn schattingen uit supermarkten in het middensegment. Goedkoper inkopen, in bulk kopen of gebruiken wat al in de kast staat verlaagt je werkelijke kosten meestal.",
        "ja": "価格は中価格帯のスーパーの目安です。安い店で買う、まとめ買いする、家にあるものを使うと、実際の費用はたいてい下がります。",
        "ko": "가격은 중간 가격대 슈퍼마켓 기준의 추정치입니다. 더 싸게 사거나 대량으로 사거나 집에 있는 재료를 쓰면 실제 비용은 대개 낮아집니다.",
        "ar": "الأسعار تقديرات من أسواق متوسطة المستوى. والشراء بأرخص أو بالجملة أو استخدام ما لديك في الخزانة يخفض تكلفتك الفعلية عادةً.",
    },
    "Do I need an account?": {
        "es": "¿Necesito una cuenta?", "fr": "Faut-il un compte ?",
        "de": "Brauche ich ein Konto?", "pt": "Preciso de conta?",
        "it": "Serve un account?", "nl": "Heb ik een account nodig?",
        "ja": "アカウントは必要ですか？", "ko": "계정이 필요한가요?",
        "ar": "هل أحتاج إلى حساب؟",
    },
    "No. There is no sign-up, no login and no paywall; every recipe, guide and language is open.": {
        "es": "No. No hay registro, ni inicio de sesión, ni muro de pago; todas las recetas, guías e idiomas están abiertos.",
        "fr": "Non. Pas d'inscription, pas de connexion, pas de paywall : toutes les recettes, tous les guides et toutes les langues sont ouverts.",
        "de": "Nein. Es gibt keine Anmeldung, keinen Login und keine Bezahlschranke; alle Rezepte, Ratgeber und Sprachen sind offen.",
        "pt": "Não. Não há registo, login nem paywall; todas as receitas, guias e idiomas estão abertos.",
        "it": "No. Non ci sono registrazione, accesso o paywall: tutte le ricette, le guide e le lingue sono aperte.",
        "nl": "Nee. Er is geen registratie, geen login en geen betaalmuur; elk recept, elke gids en elke taal is open.",
        "ja": "いいえ。登録もログインも課金もありません。すべてのレシピ、ガイド、言語を自由に利用できます。",
        "ko": "아니요. 가입도 로그인도 유료 결제도 없습니다. 모든 레시피, 가이드, 언어를 자유롭게 볼 수 있습니다.",
        "ar": "لا. لا يوجد تسجيل ولا تسجيل دخول ولا جدار دفع؛ كل الوصفات والأدلة واللغات متاحة.",
    },
    "Can I read the site in another language?": {
        "es": "¿Puedo leer el sitio en otro idioma?",
        "fr": "Puis-je lire le site dans une autre langue ?",
        "de": "Kann ich die Seite in einer anderen Sprache lesen?",
        "pt": "Posso ler o site noutro idioma?",
        "it": "Posso leggere il sito in un'altra lingua?",
        "nl": "Kan ik de site in een andere taal lezen?",
        "ja": "他の言語でも読めますか？", "ko": "다른 언어로도 볼 수 있나요?",
        "ar": "هل يمكنني قراءة الموقع بلغة أخرى؟",
    },
    "Yes. All ten languages are fully translated; switch in the header and the same page opens in that language.": {
        "es": "Sí, los diez idiomas están traducidos por completo; cambia en la cabecera y la misma página se abre en ese idioma.",
        "fr": "Oui, les dix langues sont entièrement traduites ; changez dans l'en-tête et la même page s'ouvre dans cette langue.",
        "de": "Ja, alle zehn Sprachen sind vollständig übersetzt; wechsle im Kopfbereich, und dieselbe Seite öffnet sich in dieser Sprache.",
        "pt": "Sim, os dez idiomas estão totalmente traduzidos; mude no cabeçalho e a mesma página abre nesse idioma.",
        "it": "Sì, le dieci lingue sono tradotte per intero; cambia nell'intestazione e la stessa pagina si apre in quella lingua.",
        "nl": "Ja, alle tien talen zijn volledig vertaald; wissel in de kop en dezelfde pagina opent in die taal.",
        "ja": "はい。10言語すべてが翻訳されています。ヘッダーで切り替えると、同じページがその言語で開きます。",
        "ko": "네, 열 가지 언어가 모두 번역되어 있습니다. 헤더에서 바꾸면 같은 페이지가 그 언어로 열립니다.",
        "ar": "نعم، اللغات العشر مترجمة بالكامل؛ بدّل من الترويسة لتُفتح الصفحة نفسها بتلك اللغة.",
    },
    "Something is wrong or missing. What now?": {
        "es": "Algo está mal o falta. ¿Y ahora?",
        "fr": "Quelque chose cloche ou manque. Que faire ?",
        "de": "Etwas stimmt nicht oder fehlt. Was nun?",
        "pt": "Algo está errado ou falta. E agora?",
        "it": "Qualcosa non va o manca. Che faccio?",
        "nl": "Er klopt iets niet of er ontbreekt iets. Wat nu?",
        "ja": "間違いや足りないものがあります。どうすればいいですか？",
        "ko": "틀린 점이나 빠진 것이 있습니다. 어떻게 하나요?",
        "ar": "هناك خطأ أو شيء ناقص. ماذا أفعل؟",
    },
    "Use the Contact link in the header or footer and describe the page. Price corrections and translation fixes are welcome.": {
        "es": "Usa el enlace Contacto de la cabecera o del pie y describe la página. Las correcciones de precios y de traducción son bienvenidas.",
        "fr": "Utilisez le lien Contact de l'en-tête ou du pied de page et décrivez la page. Les corrections de prix et de traduction sont les bienvenues.",
        "de": "Nutze den Kontakt-Link im Kopf- oder Fußbereich und beschreibe die Seite. Preis- und Übersetzungskorrekturen sind willkommen.",
        "pt": "Use o link Contacto no cabeçalho ou no rodapé e descreva a página. Correções de preços e de tradução são bem-vindas.",
        "it": "Usa il link Contatti nell'intestazione o nel piè di pagina e descrivi la pagina. Correzioni di prezzi e traduzioni sono benvenute.",
        "nl": "Gebruik de link Contact in de kop of voettekst en beschrijf de pagina. Prijs- en vertaalcorrecties zijn welkom.",
        "ja": "ヘッダーまたはフッターの「お問い合わせ」から、ページについてお知らせください。価格や翻訳の訂正は歓迎します。",
        "ko": "헤더나 푸터의 문의 링크로 페이지를 알려 주세요. 가격과 번역 정정은 환영합니다.",
        "ar": "استخدم رابط التواصل في الترويسة أو التذييل وصف الصفحة. نرحّب بتصحيحات الأسعار والترجمة.",
    },
    "Browse all recipes": {
        "es": "Ver todas las recetas", "fr": "Voir toutes les recettes",
        "de": "Alle Rezepte ansehen", "pt": "Ver todas as receitas",
        "it": "Vedi tutte le ricette", "nl": "Bekijk alle recepten",
        "ja": "すべてのレシピを見る", "ko": "모든 레시피 보기", "ar": "تصفّح كل الوصفات",
    },
    "Guide": {
        "es": "Guía", "fr": "Guide", "de": "Anleitung", "pt": "Guia", "it": "Guida",
        "nl": "Gids", "ja": "ガイド", "ko": "가이드", "ar": "دليل",
    },
}

LANGS = ["es", "fr", "de", "pt", "it", "nl", "ja", "ko", "ar"]

# Strings retired from the page. They are deleted from every dictionary so a
# stale translation cannot linger; add to this list instead of leaving dead keys.
REMOVED = [
    "The Blog holds 14 long guides on shopping, meal planning, storage and kitchen gear. Each one shows its publish date and links back to the recipes it applies to, so a strategy leads straight to a dish.",
]
FAQ_IDS = ["faq-cost", "faq-total", "faq-account", "faq-language", "faq-fix"]


def t(text):
    """English source text, checked to exist in the translation table."""
    if text not in STRINGS:
        raise SystemExit("missing translation entry: " + text[:60])
    return text


def esc(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                .replace('"', "&quot;"))


def write_dictionaries():
    added = 0
    for lang in LANGS:
        path = os.path.join(ROOT, "i18n", lang + ".json")
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        changed = 0
        for stale in REMOVED:
            if stale in data:
                del data[stale]
                changed += 1
        for english, table in STRINGS.items():
            if not data.get(english):
                data[english] = table[lang]
                changed += 1
        if changed:
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
        print("%s: added %d strings" % (lang, changed))
        added += changed
    print("strings added:", added)


def render():
    lead = t("SaverBites prices home cooking down to the gram. This page shows where every recipe, tool and guide is, and how to read the costs.")
    sections = [
        ("what", t("What SaverBites does"), [
            t("SaverBites is a budget recipe site for anyone cooking to a limit: students, families, and anyone tired of guessing what dinner costs. Every recipe is built the same way, so two dishes can be compared on price instead of guesswork."),
        ]),
        ("home", t("Start on the homepage"), [
            t("The round buttons filter the recipe grid. Tap Under $10, Pasta, One Pot, Vegetarian or Quick to narrow the list, and All Recipes to bring everything back. Filtering happens on the page, so nothing reloads."),
            t("Today's Picks shows three recipes for the current day. The set changes at midnight UTC, so tomorrow brings a different three, while reloading on the same day keeps the same ones."),
        ]),
        ("recipe", t("Read a recipe audit"), [
            t("Every recipe opens with the total cost, the cost per serving, and the prep, cook and total times."),
            t("The Component Unit Ledger lists each ingredient with a US measure, a metric measure, the unit cost and the line total. The last two rows give the whole recipe yield and the cost per serving."),
            t("The Optimization Steps are the method. Kitchen Field Notes, called Auditor's Notes on older pages, hold the tips that keep the cost down, and Related Audits link to recipes with a similar price or technique."),
        ]),
        ("find", t("Find recipes and guides"), [
            t("The Recipes menu lists Pasta Dishes, One Pot Meals, Vegetarian, Under $10 and All Recipes. Each category page shows only that group and keeps the language you are reading."),
            t("The Blog collects in-depth guides on shopping, meal planning, storage and kitchen gear. Each one shows its publish date and links back to the recipes it applies to, so a strategy leads straight to a dish."),
        ]),
        ("language", t("Change the language"), [
            t("The language menu in the header switches between the ten languages. The page you are reading reopens at the same place in the new language, and your choice is remembered next time."),
        ]),
        ("contact", t("Contact and corrections"), [
            t("The contact form opens your own email app with the message already written, so nothing is sent until you press send there. Use it for recipe requests, price corrections or anything that looks wrong."),
        ]),
    ]

    faq = [
        (t("How is the cost per serving worked out?"),
         t("Every ingredient's line total is added up, then divided by the number of servings. Both figures are printed at the bottom of the ledger table.")),
        (t("Why is my total different from the one on the page?"),
         t("Prices are mid-range supermarket estimates. Shopping cheaper, buying in bulk or using what is already in the cupboard usually brings your real cost down.")),
        (t("Do I need an account?"),
         t("No. There is no sign-up, no login and no paywall; every recipe, guide and language is open.")),
        (t("Can I read the site in another language?"),
         t("Yes. All ten languages are fully translated; switch in the header and the same page opens in that language.")),
        (t("Something is wrong or missing. What now?"),
         t("Use the Contact link in the header or footer and describe the page. Price corrections and translation fixes are welcome.")),
    ]

    # Table of contents reuses the section headings, so each label is one
    # translation, not two.
    toc = "\n".join(
        '                    <li><a href="#%s">%s</a></li>' % (sid, title)
        for sid, title, _ in sections
    ) + '\n                    <li><a href="#faq">%s</a></li>' % t("Questions and answers")

    body = []
    for sid, title, paragraphs in sections:
        body.append('            <section id="%s">' % sid)
        body.append('                <h2>%s</h2>' % title)
        for paragraph in paragraphs:
            body.append('                <p>%s</p>' % paragraph)
        body.append('            </section>')

    faq_html = ["            <section id=\"faq\">",
                '                <h2>%s</h2>' % t("Questions and answers")]
    for index, (question, answer) in enumerate(faq):
        faq_html.append('                <div class="faq">')
        faq_html.append('                    <h3 id="%s">%s</h3>' % (FAQ_IDS[index], question))
        faq_html.append('                    <p>%s</p>' % answer)
        faq_html.append('                </div>')
    faq_html.append('            </section>')

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": SITE + "guide.html#webpage",
                "url": SITE + "guide.html",
                "name": t("How to Use SaverBites") + " — SaverBites",
                "description": lead,
                "inLanguage": "en",
                "isPartOf": {"@id": SITE + "#website"},
            },
            {
                "@type": "FAQPage",
                "@id": SITE + "guide.html#faq",
                "name": t("Questions and answers"),
                "inLanguage": "en",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": question,
                        "acceptedAnswer": {"@type": "Answer", "text": answer},
                    }
                    for question, answer in faq
                ],
            },
        ],
    }

    header = """    <header class="site-header">
        <div class="header-container">
            <a href="index.html" class="logo">SAVER<span class="logo-accent" style="color: var(--accent-color);">BITES</span></a>
            <button class="navtog" id="sb-navtog" type="button" aria-expanded="false" aria-controls="sb-nav">Menu</button>
            <nav class="nav" id="sb-nav" aria-label="Main">
                <a href="index.html" class="nav-link">Home</a>
                <div class="navutil">
                    <div class="dd">
                        <button class="ddbtn" id="sb-recipesbtn" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="sb-recipesmenu"><span>Recipes</span> <span aria-hidden="true">&#9662;</span></button>
                        <div class="ddmenu" id="sb-recipesmenu" role="menu">
                            <div class="ddgroup" role="none">
                                <div class="grp">Categories</div>
                                <a role="menuitem" href="pasta.html">Pasta Dishes</a>
                                <a role="menuitem" href="onepot.html">One Pot Meals</a>
                                <a role="menuitem" href="vegetarian.html">Vegetarian</a>
                                <a role="menuitem" href="index.html#full-recipe-grid">Under $10</a>
                                <a role="menuitem" href="index.html">All Recipes</a>
                            </div>
                        </div>
                    </div>

                    <a class="nav-link nav-blog" href="blog.html">Blog</a>
                    <a class="nav-link nav-guide active" href="guide.html">%s</a>
                    <a class="nav-link nav-contact" href="contact.html">Contact</a>
                </div>
            </nav>
        </div>
    </header>""" % t("Guide")

    footer = """    <footer class="footer" style="background-color: #141312; color: #fff; padding: 40px 20px; text-align: center;">
        <p>&copy; 2026 SaverBites. All rights reserved.</p>
        <div style="margin-top: 15px; font-size: 0.9rem;">
            <a href="about.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">About</a> |
            <a href="blog.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">Blog</a> |
            <a href="contact.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">Contact</a> |
            <a href="privacy.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">Privacy Policy</a> |
            <a href="terms.html" style="color: var(--accent-color); margin: 0 10px; text-decoration: none;">Terms</a>
        </div>
    </footer>"""

    page = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>%(title)s — SaverBites</title>
    <link rel="canonical" href="%(url)s">
    <meta name="description" content="%(desc)s">
    <meta property="og:title" content="%(title)s — SaverBites">
    <meta property="og:type" content="article">
    <meta property="og:site_name" content="SaverBites">
    <meta property="og:description" content="%(desc)s">
    <meta property="og:url" content="%(url)s">
    <meta name="twitter:card" content="summary">
    <meta name="twitter:title" content="%(title)s — SaverBites">
    <meta name="twitter:description" content="%(desc)s">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,700&family=IBM+Plex+Mono:wght@400;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="css/style.css">
    <script type="application/ld+json">
%(jsonld)s
    </script>
<script data-goatcounter="https://saverbites.goatcounter.com/count"
        async src="//gc.zgo.at/count.js"></script>
</head>
<body>

%(header)s

    <main>
        <div class="guide-wrap">
            <span class="guide-tag">%(tag)s</span>
            <h1>%(h1)s</h1>
            <p class="guide-lead">%(lead)s</p>

            <nav class="guide-toc" aria-labelledby="guide-toc-title">
                <h2 id="guide-toc-title">%(toc_title)s</h2>
                <ul>
%(toc)s
                </ul>
            </nav>

%(body)s

%(faq)s

            <p class="guide-cta"><a href="index.html">%(cta)s</a> <span aria-hidden="true">&rarr;</span></p>
        </div>

        <div class="ad-wrap" aria-label="Advertisement">
            <div class="ad-slot ad-leaderboard">
                <div class="ad-slot-label">ADVERTISEMENT</div>
                <div class="ad-box">
<script>
  atOptions = {
    'key' : '5a616e6bc64b3fbf7bc273b4a230b5af',
    'format' : 'iframe',
    'height' : 250,
    'width' : 300,
    'params' : {}
  };
</script>
<script data-cfasync="false" src="https://bicea.org/22/5a616e6bc64b3fbf7bc273b4a230b5af"></script>
                </div>
            </div>
        </div>
    </main>

%(footer)s

</body>
</html>
""" % {
        "title": t("User Guide"),
        "url": SITE + "guide.html",
        "desc": esc(lead),
        "jsonld": json.dumps(ld, indent=4, ensure_ascii=False),
        "header": header,
        "tag": t("User Guide"),
        "h1": t("How to Use SaverBites"),
        "lead": lead,
        "toc_title": t("On this page"),
        "toc": toc,
        "body": "\n".join(body),
        "faq": "\n".join(faq_html),
        "cta": t("Browse all recipes"),
        "footer": footer,
    }

    path = os.path.join(ROOT, "guide.html")
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(page)
    print("wrote guide.html (%d bytes)" % len(page))


if __name__ == "__main__":
    write_dictionaries()
    render()
