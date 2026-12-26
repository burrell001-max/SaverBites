# SaverBites AdSense review notes

Generated for the AdSense review pass on saverbites.xyz.

## 1. Prices and claims

- No receipt data (store, city, date, package size) was supplied, so every price is now labelled an estimate.
- Removed review wording: AUDIT ID -> ESTIMATE ID, AUDIT TICKET -> COST ESTIMATE, Auditor's Notes -> Kitchen Field Notes, Related Audits -> Related Recipes, View Full Audit -> View Full Recipe, and page titles that used Audit/Audited.
- Ticket labels now read ESTIMATED TOTAL COST / ESTIMATED PER SERVING; ledger and card labels now read EST. UNIT COST, EST. TOTAL COST and EST. PER SERVING.
- Every recipe page now carries: 'Estimated costs only, not store prices. Prices vary by store, city, date and package size.'
- About, Terms, Privacy, Contact and Price Tracker now say costs are estimates, not receipt data or store quotes. Kent Williams is named as operator/author.
- prices.json note and store field now say 'estimate only, not store-checked'.

## 2. Recipe cost arithmetic

Checked: all 57 English recipe pages (root pages plus the recipes/ copies).

Fixed:
- smoky-black-bean-sweet-potato-tacos: 2 x 400 g black beans at $0.0015/g = $1.20 (was $1.18). Ticket total $4.07 (was $4.05), per serving $1.02 (was $1.01).
- Per-serving rounding fixed to match the ledger sum: cabbage-egg-noodle-stir-fry $0.62 -> $0.63; garlicky-white-bean-toast $0.74 -> $0.75; golden-turmeric-rice-pilaf $0.30 -> $0.31; tuna-white-bean-pasta $1.33 -> $1.34.
- Ledger ticket totals now use the full 5-column ledger tables in the build check (20 pages were previously skipped by the price check because their table lacked the 5col marker).
- Remaining ledger rows check out. Four rows that look odd are format-only, not errors: 2 medium onions (220 g) at $0.0014/g = $0.31; half a lemon at $0.25 each = $0.13; 1.2 L stock at $0.0004/ml = $0.48; 1 large onion (150 g) at $0.0014/g = $0.21.

## 3. Recipes also on hearth-and-harvest.xyz

| SaverBites recipe | Hearth & Harvest recipe | Risk | Proposal |
|---|---|---|---|
| Creamy Tomato Pasta (creamy-tomato-pasta.html) | Creamy Tomato Pasta (creamy-tomato-pasta.html) | Same dish, same title | Remove from SaverBites or rewrite as a cost-only analysis page without repeated recipe steps. |
| Egg Fried Rice Economics (egg-fried-rice-economics.html) | 15-Minute Egg Fried Rice (egg-fried-rice.html) | Same dish | Rewrite SaverBites page to keep only the cost/timing analysis and link to a unique recipe, or remove it. |
| Garlic & Oil Pasta (garlic-oil-pasta.html) | Garlic & Oil Pasta (garlic-oil-pasta.html) | Same dish | Remove from one site. SaverBites also has a second Aglio e Olio page (aglio-e-olio-pantry-staples.html) on the same dish; keep only one. |
| Aglio e Olio (aglio-e-olio-pantry-staples.html) | Garlic & Oil Pasta (garlic-oil-pasta.html) | Same dish as HH and as SaverBites garlic-oil-pasta | Merge into one SaverBites page or remove. |
| One-Pan Pasta (one-pan-pasta.html) | One-Pan Tomato & Basil Pasta (one-pan-pasta.html) | Same dish family, near-same title | Rewrite SaverBites as a cost comparison or remove. |
| Baked Ziti Efficiency Blueprint (baked-ziti-efficiency.html) | Baked Ziti (baked-ziti.html) | Same dish | Rewrite with a unique angle or remove. |
| Sheet-Pan Sausage & Pepper Tray Bake (sausage-pepper-tray-bake.html) | Sheet-Pan Sausage and Peppers (sheet-pan-sausage-peppers.html) | Same dish | Remove from one site; keep the cost page on SaverBites only if rewritten. |
| Budget Shakshuka (budget-shakshuka.html) | Chickpea Shakshuka (chickpea-shakshuka.html) | Same dish concept | Differentiate (SaverBites is egg-based) or remove one. |
| Chili Con Carne (chili-con-carne-bean-ratio.html) | Dutch Oven Beef Chili (dutch-oven-beef-chili.html) | Same dish family | Keep SaverBites only as a bean-ratio cost analysis, or remove. |
| Coconut Curry Chickpeas (coconut-curry-chickpeas.html) | Vegetable Curry (vegetable-curry.html) | Similar dish | Rewrite or remove one. |
| Mushroom Barley Risotto-Style Pot (mushroom-barley-risotto-pot.html) | Creamy Gourmet Mushroom Risotto (creamy-mushroom-risotto.html) | Similar dish | Differentiate with barley cost angle or remove. |
| Peanut Butter Noodle Sauce (peanut-butter-noodle-sauce.html) | 20-Minute Sesame Noodles (sesame-noodles.html) | Similar sauce/noodle dish | Low risk; keep if wording and ingredients stay distinct. |
| Beef & Cabbage Rice Bowl (beef-cabbage-rice-bowl.html) | Korean-Style Beef Rice Bowls (korean-beef-rice-bowls.html) | Similar format | Low risk; rewrite title/intro if needed. |
| Chicken Noodle Soup (chicken-noodle-soup.html) | Lemon Chicken Orzo Soup (lemon-chicken-orzo-soup.html) | Similar category | Low risk; keep. |

Strongest action: remove or rewrite the first seven rows first (pasta dishes and egg fried rice).

## 4. Stock photos

Every photo in the repo is a stock/third-party photo (local `images/*.webp` copies and `images.unsplash.com` URLs). No original photography is in the repo. Flags are from a visual review of the recipe card photos.

### Recipe card photos that do not clearly show the dish (replace)

| Photo | Used on | Problem |
|---|---|---|
| `images/brown-butter-sage-matrix.webp` | index.html, pasta.html, vegetarian.html | Shows sauteed mushrooms in a pan, not gnocchi. |
| `images/red-sauce-audit-whole-tomatoes.webp` | index.html, pasta.html, vegetarian.html | Shows a bowl of smooth tomato sauce, not whole peeled tomatoes. |
| `images/homemade-hummus.webp` | index.html, vegetarian.html | Shows a grain bowl with egg and vegetables, not hummus. |
| `images/carbonara-hard-cheese-guanciale.webp` | index.html, pasta.html | Shows creamy mushroom/white pasta, not spaghetti carbonara with guanciale. |
| `images/lemon-pepper-chicken.webp` | index.html, onepot.html | Shows a pale cutlet (looks like fish) with lemon, not clearly crispy chicken thighs. |
| `photo-1565299624946-b28f40a0ae38` | index.html, smoky-black-bean-sweet-potato-tacos.html, vegetarian.html | Shows a round flatbread/pizza, not tacos. |
| `photo-1525351484163-7529414344d8` | budget-shakshuka.html, index.html, onepot.html, vegetarian.html | Shows an egg on toast, not shakshuka in a tomato skillet. |
| `photo-1603133872878-684f208fb84b` | cabbage-egg-noodle-stir-fry.html, index.html, vegetarian.html | Shows fried rice with egg, not cabbage and egg noodles. |
| `photo-1473093295043-cdd812d0e601` | creamy-tuscan-butter-beans.html, index.html, onepot.html, vegetarian.html | Shows pasta with greens, not creamy butter beans. |
| `photo-1504674900247-0877df9cc836` | index.html, onepot.html, sheet-pan-chicken-and-roots.html | Shows bowls of soup/stew with bread, not sheet-pan chicken thighs and root vegetables. |
| `photo-1551183053-bf91a1d81141` | index.html, pasta.html, tuna-white-bean-pasta.html | Shows creamy mushroom pasta; no tuna or white beans visible. |
| `photo-1555939594-58d7cb561ad1` | index.html, onepot.html, sausage-pepper-tray-bake.html | Shows sliced meat on a board, not sausages and peppers on a baking tray. |
| `photo-1546833999-b9f581a1996d` | index.html, onepot.html, spiced-carrot-red-lentil-dal.html, vegetarian.html | Shows a thali platter with several bowls, not clearly carrot red lentil dal. |
| `photo-1484723091739-30a097e8f929` | baked-banana-oat-bars.html, index.html, vegetarian.html | Shows a bowl of porridge/oatmeal with banana, not cut breakfast bars. |
| `photo-1505253716362-afaea1d3d1af` | index.html, spinach-feta-filo-pie.html, vegetarian.html | Shows bowls of salad/dip, not spinach and feta filo pie. |
| `photo-1601050690597-df0568f70950` | index.html, onepot.html, tomato-bread-soup.html, vegetarian.html | Shows fried pastries with dip, not tomato and bread soup. |
| `photo-1476224203421-9ac39bcb3327` | baked-bean-cornbread-skillet.html, index.html, onepot.html, vegetarian.html | Shows flatbread/pizza with cheese on a board, not a bean and cornbread skillet. |
| `photo-1512058564366-18510be2db19` | golden-turmeric-rice-pilaf.html, index.html, onepot.html, vegetarian.html | Shows paella-style rice with seafood/lemon, not plain golden turmeric rice pilaf. |
| `photo-1482049016688-2d3e1b311543` | garlicky-white-bean-toast.html, index.html, vegetarian.html | Shows a dark bowl with egg/toast; white beans are not visible. |
| `photo-1547592180-85f173990554` | art-of-the-micro-prep.html, blog.html, freezer-inventory-card.html, index.html, onepot.html, slow-cooker-pinto-bean-soup.html, vegetarian.html | Shows noodle/vegetable soup, not clearly pinto bean soup; the same photo is reused for meal-prep containers and frozen soup elsewhere on the site. |

### Recipe card photos to check (loose match)

| Photo | Used on | Note |
|---|---|---|
| `photo-1546549032-9571cd6b27df` | index.html, onepot.html, pasta.html | Pasta with green vegetables/peas; not clearly garlic parmesan noodles. |
| `photo-1481931098730-318b6f776db0` | index.html, mushroom-barley-risotto-pot.html, onepot.html, vegetarian.html | Mushroom dish on plates; barley risotto is not clear. |
| `photo-1516684732162-798a0062be99` | beef-cabbage-rice-bowl.html, index.html | Rice bowl with a dark side; beef and cabbage are not clear. |
| `photo-1546069901-ba9599a7e63c` | index.html, pasta.html, peanut-sesame-cucumber-noodles.html, vegetarian.html | Colourful salad-style bowl; noodles and cucumber are not clear. |
| `photo-1505253716362-afaea1d3d1af` | index.html, spinach-feta-filo-pie.html, vegetarian.html | Salad/dip bowls; not clearly filo pie. |

### Other recipe card photos (clear enough)

All other recipe card photos show a matching dish: aglio-e-olio-pantry-staples, baked-ziti-efficiency, beef-and-barley-stew, budget-jambalaya, budget-pasta-salad-matrix, bulk-pasta-boxed-vs-fresh, cacio-e-pepe-blueprint, chana-masala-budget, chicken-noodle-soup, chicken-chickpea-curry-pot, chili-con-carne-bean-ratio, coconut-curry-chickpeas, creamy-tomato-pasta, crispy-tofu, dry-vs-canned-black-beans, egg-fried-rice-economics, garlic-oil-pasta, greek-lentil-soup, lentil-and-sausage-stew, lentil-bolognese, lentil-cottage-pie, loaded-lentil-stew, one-pan-pasta, one-pot-chicken-and-rice, peanut-butter-noodle-sauce, potato-frittata-efficiency, roasted-chickpea-audit, savory-oat-congee, sheet-pan-seasonal-audit, skillet-fajita-rice, stovetop-mac-and-cheese, stretching-the-protein-bolognese, zero-waste-pesto.

### Article and guide photos (illustrative stock)

- `https://images.unsplash.com/photo-1556910103-1c02745aae4d?w=1000&q=80` - Cast iron skillet on a stovetop (3-kitchen-tools-worth-your-money.html)
- `https://images.unsplash.com/photo-1542838132-92c53300491e?w=1000&q=80` - Grocery shopping cart in a supermarket aisle (5-core-shopping-rules.html)
- `https://images.unsplash.com/photo-1547592180-85f173990554?w=1000&q=80` - Stacked meal prep containers on a counter (art-of-the-micro-prep.html)
- `https://images.unsplash.com/photo-1542838132-92c53300491e?w=600` - Grocery shopping cart (blog.html)
- `https://images.unsplash.com/photo-1506368249639-73a05d6f6488?w=600` - Spices in jars (blog.html)
- `https://images.unsplash.com/photo-1547592180-85f173990554?w=600` - Meal prep containers (blog.html)
- `https://images.unsplash.com/photo-1590779033100-9f60a05a013d?w=600` - Fresh vegetables (blog.html)
- `https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=600` - High protein healthy plate (blog.html)
- `https://images.unsplash.com/photo-1556910103-1c02745aae4d?w=600` - Cooking pan close up (blog.html)
- `https://images.unsplash.com/photo-1505576399279-565b52d4ac71?w=600` - Healthy grains oats (blog.html)
- `https://images.unsplash.com/photo-1595855759920-86582396756a?w=600` - Frozen healthy produce (blog.html)
- `https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=600` - Vegetable salad bowl (blog.html)
- `https://images.unsplash.com/photo-1534422298391-e4f8c172dddb?w=600` - Homemade soup bowl (blog.html)
- `https://images.unsplash.com/photo-1556910103-1c02745aae4d?auto=format&fit=crop&w=600&q=80` - Kitchen counter with a notebook, scale, and pantry jars (blog.html)
- `https://images.unsplash.com/photo-1506368249639-73a05d6f6488?auto=format&fit=crop&w=600&q=80` - Spice jars and pantry ingredients arranged on a counter (blog.html)
- `https://images.unsplash.com/photo-1490645935967-10de6ba17061?auto=format&fit=crop&w=600&q=80` - Prepared lunch bowls lined up on a kitchen counter (blog.html)
- `https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=600&q=80` - Portions of frozen soup stacked in containers (blog.html)
- `https://images.unsplash.com/photo-1534422298391-e4f8c172dddb?w=1000&q=80` - A bowl of homemade soup (cheap-umami.html)
- `https://images.unsplash.com/photo-1490645935967-10de6ba17061?w=1000&q=80` - A high protein plate with eggs, beans, and greens (cheapest-protein-metrics-ranked.html)
- `https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=1000&q=80` - Portions of frozen soup stacked in containers (freezer-inventory-card.html)
- `https://images.unsplash.com/photo-1595855759920-86582396756a?w=1000&q=80` - Frozen vegetables in a bag (frozen-vs-fresh.html)
- `https://images.unsplash.com/photo-1490645935967-10de6ba17061?auto=format&fit=crop&w=1000&q=80` - Prepared lunch bowls lined up on a kitchen counter (leftover-yield-log.html)
- `https://images.unsplash.com/photo-1506368249639-73a05d6f6488?w=1000&q=80` - Spices and dry goods in glass jars on a shelf (minimalist-budget-pantry-blueprint.html)
- `https://images.unsplash.com/photo-1556910103-1c02745aae4d?auto=format&fit=crop&w=1000&q=80` - Kitchen counter with a notebook, scale, and pantry jars (pantry-cost-audit.html)
- `https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=1000&q=80` - A colorful vegetable salad bowl (plant-based-on-a-dime.html)
- `https://images.unsplash.com/photo-1506368249639-73a05d6f6488?auto=format&fit=crop&w=1000&q=80` - Spice jars and pantry ingredients arranged on a counter (substitution-matrix.html)
- `https://images.unsplash.com/photo-1505576399279-565b52d4ac71?w=1000&q=80` - Bulk grains and oats in bins (when-buying-bulk-saves-money.html)
- `https://images.unsplash.com/photo-1590779033100-9f60a05a013d?w=1000&q=80` - Fresh vegetables on a cutting board (zero-waste-hacks.html)

## 5. Author, Contact, Privacy, Terms

- Named author Kent Williams added as a byline on all 57 recipe pages and the recipes/ copies, in recipe JSON-LD (`author` -> Person), and on About with an 'About the author' section.
- Contact page names Kent Williams and links to the author section; the mailto address is info@saverbites.xyz.
- Privacy page updated to name the operator (Kent Williams) and already describes Google AdSense cookies, consent mode, opt-out links and third parties.
- Terms page updated: pricing section now says estimates, not store quotes or receipt data; removed the old audit phrasing; named the operator; updated date to December 2026.

## 6. Under $10 filtered view

- The Recipes menu link now opens `index.html?filter=under-10#full-recipe-grid`.
- index.html reads the `filter` query parameter on load and applies the existing Under $10 card filter (52 cards match), sets the active filter button and scrolls to the grid.

## 7. ads.txt and AdSense meta

- `ads.txt` already contained `google.com, pub-5783852883880667, DIRECT, f08c47fec0942fa0`.
- Added `<meta name="google-adsense-account" content="ca-pub-5783852883880667">` to every page (English and translated) and to tools/enhance_site.py + tools/audit.py so it is kept on future builds.
