// Shop fronts near the camera, in real depth: posts, windows, doors, signs, awnings, shutters and stands outside, with a lit room behind the glass.
//
// Which walls have shops comes from front-places.js, their names from signs.js (those outside the city, in squares with an m behind their name, have none). Real: the names, and roughly where along the wall they are. The kind of shop is guessed from its name and the list the name came from.
// Everything else is made up: what a shop looks like, what is in it, and which shops without a known name there are.
// The rooms are not modelled: they are pictures with a depth to each point (site/data/shops.webp, tools/shops), and the shader finds what a look through the glass meets. So a shop costs a few hundred triangles.
// Further off than uNear, facade.js draws shops flat on the wall. Both take the same number for the same stretch of wall (hash()), so doors, shutters and awnings mostly agree.
import * as THREE from 'three';
import { GROUND, ground as groundFloor, piece } from './ground-floors.js';
import { shared } from './railway.js';
import { hash, SHOP } from './front-places.js';
import { Flat, HOLE } from './signs.js';
import { handOver, opened } from './unpack.js';
import { lean } from './bytes.js';
import { WAITS, board, crates, delivery, planters, posters } from './shop-life.js';
import { breath } from './helper.js';

const CELL = 2000, PATCH = 50, WIDE = 512, HIGH = 304;
/** The pictures in shops.webp, in the order of tools/shops/pack.py. */
const LAYERS = 'deli market cafe restaurant bar pizza clothes books pharmacy bank salon spa laundry wine thrift phones office empty food cakes curtain figures gifts bottles care plants shoes tools seats fruit flowers papers scrawl'.split(' '), at = Object.fromEntries(LAYERS.map((n, i) => [n, i]));
const { floor, max, min, abs, sin, cos, PI, hypot } = Math, fract = v => v - floor(v), lin = h => [1, 3, 5].map(i => (parseInt(h.slice(i, i + 2), 16) / 255) ** 2.2);

/** What a shop is, by words in its name, else by the list the name came from. Each: rooms, what is in the window, what may stand outside. */
const KINDS = {
  deli: [['deli'], ['food', 'food', 'plants'], 'fruit'], market: [['market', 'deli'], ['food'], 'fruit'], cafe: [['cafe'], ['cakes', 'seats', 'seats', ''], 'board'], food: [['restaurant', 'restaurant', 'cafe'], ['curtain', 'plants', '', 'seats'], 'board'], bar: [['bar'], ['', 'curtain', 'bottles'], 'board'], pizza: [['pizza'], ['', 'seats'], 'board'],
  clothes: [['clothes'], ['figures', 'figures', 'shoes'], ''], gifts: [['thrift', 'books'], ['gifts', 'gifts', 'shoes'], 'board'], books: [['books'], ['gifts'], 'board'], pharmacy: [['pharmacy'], ['care'], ''], bank: [['bank'], [''], ''], hair: [['salon'], ['', 'plants', 'gifts'], 'board'], spa: [['spa'], ['plants', 'gifts', ''], 'board'], laundry: [['laundry'], ['', 'plants'], ''],
  wine: [['wine'], ['bottles'], 'board'], tools: [['thrift'], ['tools', 'food'], ''], phones: [['phones'], ['', 'care'], ''], office: [['office'], ['', 'plants'], ''], florist: [['books'], ['plants'], 'flowers'], empty: [['empty'], [''], ''], shoes: [['clothes'], ['shoes'], ''],
}, WORDS = [
  [/banana republic|old navy|nike|adidas|levi'?s|h ?& ?m\b|madewell|crew\b|club monaco|lululemon|anthropologie|urban outfitters|carhartt|abercrombie|hollister|aritzia|ralph lauren|calvin klein|tommy hilfiger|patagonia|north face|bloomingdale|nordstrom|t\.?j\.? ?maxx|marshalls|burlington|ross\b|primark|allsaints|theory\b|gucci|prada|chanel|dior|vuitton|hermes|burberry|men'?s wearhouse/i, 'clothes'], [/sephora|ulta\b|kiehl|l'occitane|bath ?& ?body|glossier|aesop|body shop/i, 'pharmacy'], [/best buy|t-?mobile|at ?& ?t|warby/i, 'phones'], [/target\b|costco|wegmans|stop ?& ?shop|food bazaar|western beef/i, 'market'], [/barnes|strand\b|lego\b|michaels/i, 'books'],   // chains whose names do not say what they sell
  [/pizz|slice\b|burger|chicken|taco|burrito|halal|kebab|gyro|falafel|dumpling|noodle|fried|mcdonald|wendy|popeyes|subway|chipotle|sweetgreen|shack|bagel|hot dog|empanada|wok|ramen|poke|salad/i, 'pizza'], [/coffee|caf[eé]|espresso|starbucks|dunkin|bak(ery|e)|tea\b|boba|donut|cake|pastr|patisserie|p[aâ]tisserie|cream|gelato|juice|chocolat|sweets|pret\b|croissant/i, 'cafe'], [/pharm|drug|duane|cvs|walgreen|rite aid|apothec/i, 'pharmacy'], [/bank|chase|citi\b|credit union|capital one|wells fargo/i, 'bank'],
  [/wine|liquor|spirits|bottle/i, 'wine'], [/laundr|cleaner|wash\b|suds/i, 'laundry'], [/nail|spa\b|massage|lash|brow|wax|tan\b|beauty|skin/i, 'spa'], [/salon|hair|barber|cuts?\b|blow|styl/i, 'hair'], [/flor(ist|al)|flower|garden|plants?\b/i, 'florist'], [/supermarket|food ?town|key food|trader|whole foods|c-?town|associated|fairway|gristedes|aldi|morton/i, 'market'], [/deli|grocer|market|mini ?mart|convenience|gourmet|smoke|tobacco|vape|news|candy|7-?eleven|farm|fruit|produce/i, 'deli'],
  [/pub\b|\bbar\b|tavern|lounge|saloon|taproom|ale ?house|club|beer|brew|inn\b/i, 'bar'], [/book|comic|librair|print|art\b|gallery|toy|gift/i, 'books'], [/shoe|sneaker|foot|boot|leather|bag/i, 'shoes'], [/hardware|paint|lumber|locksmith|99|dollar|discount|home\b|housewares|variety|staples|depot/i, 'tools'], [/mobile|wireless|at&t|verizon|phone|electronic|apple|computer|optic|vision|eye|jewel|watch/i, 'phones'], [/cloth|fashion|boutique|apparel|dress|vintage|wear|uniqlo|gap\b|zara|tailor|macy/i, 'clothes'], [/dent|medic|clinic|doctor|realt|insur|tax|law|school|academy|gym|fitness|yoga|vet|pet|studio|post|ups\b|fedex/i, 'office'],
];
const BY = { eat: 'food', food: 'deli', hair: 'hair', shop: 'office', care: 'laundry', chain: 'clothes' }, UNNAMED = ['clothes', 'gifts', 'deli', 'phones', 'office', 'tools', 'clothes', 'hair', 'gifts', 'cafe', 'empty', 'books', 'spa', 'shoes', 'office', 'florist'];
const kindOf = (name, t, l) => WORDS.find(([w]) => w.test(name))?.[1] || (t === 'shop' ? ['gifts', 'clothes', 'office', 'shoes', 'tools', 'books'][floor(l * 6)] : BY[t]) || 'gifts';
// What stands on the board of a shop that no register names: only words for what is sold there, made up, never a name. Where many shops write Chinese too, the same in Chinese.
const SAYS = {
  deli: 'Deli|\u96dc\u8ca8 Grocery|\u96dc\u8ca8 Deli & Grocery|\u96dc\u8ca8 Mini Market|\u8d85\u7d1a\u5e02\u5834', clothes: 'Clothing|\u670d\u88dd Fashion|\u6642\u88dd Menswear|\u7537\u88dd Boutique|\u6642\u88dd', gifts: 'Gifts|\u79ae\u54c1 Cards & Gifts|\u79ae\u54c1 Souvenirs|\u7d00\u5ff5\u54c1', phones: 'Phones|\u624b\u6a5f Phone Repair|\u624b\u6a5f\u7dad\u4fee Electronics|\u96fb\u5668',
  office: 'Travel|\u65c5\u884c\u793e Tax Services|\u5831\u7a05 Insurance|\u4fdd\u96aa Real Estate|\u5730\u7522', tools: 'Hardware|\u4e94\u91d1 Housewares|\u5bb6\u5ead\u7528\u54c1 Paint & Hardware|\u4e94\u91d1', hair: 'Barber Shop|\u7406\u9aee Hair Salon|\u9aee\u5eca Haircuts|\u7406\u9aee', cafe: 'Cafe|\u5496\u5561 Coffee|\u5496\u5561 Bakery|\u9905\u5e97 Tea|\u8336', books: 'Books|\u66f8\u5e97 Used Books|\u66f8\u5e97 Books & Cards|\u66f8\u5e97',
  spa: 'Nails|\u7f8e\u7532 Beauty|\u7f8e\u5bb9 Nails & Spa|\u7f8e\u7532', shoes: 'Shoes|\u978b\u5e97 Shoe Repair|\u4fee\u978b Sneakers|\u7403\u978b', florist: 'Flowers|\u82b1\u5e97 Florist|\u82b1\u5e97 Flowers & Plants|\u82b1\u5e97', empty: 'For Rent|\u62db\u79df Store For Rent|\u62db\u79df',
}, SPLIT = Object.fromEntries(Object.entries(SAYS).map(([k, v]) => [k, v.split(/(?<=[^\x00-\x7f]) /).map(q => q.split('|'))])), PAINTED = { deli: 'food', cafe: 'eat', hair: 'hair', spa: 'hair', florist: 'care' };
/** Chinatown in Manhattan, downtown Flushing, and Eighth Avenue in Sunset Park; the edges are rough. */
const chinese = (x, y) => x > -4270 && x < -3380 && y > -1945 && y < -1165 || x > 9800 && x < 10650 && y > 2660 && y < 3780 || y < -9040 && y > -10800 && abs(x + 3953 + (y + 9128) * -.865) < 150;

// Other tongues than Chinese (job 233): the same made-up words for trades, in the order of SAYS, where a street is known for them. Never a name. A dash keeps the English.
const T = v => Object.fromEntries(Object.entries(v).map(([k, w]) => [k, w.split('|')])), TONGUES = {
  ko: T({ deli: '델리|식품|식품점|마트', clothes: '의류|패션|남성복|부티크', gifts: '선물|카드 선물|기념품', phones: '휴대폰|휴대폰 수리|전자제품', office: '여행사|세무|보험|부동산', tools: '철물|생활용품|페인트 철물', hair: '이발소|미용실|헤어컷', cafe: '카페|커피|베이커리|차', books: '서점|헌책|책 카드', spa: '네일|뷰티|네일 스파', shoes: '신발|구두 수선|운동화', florist: '꽃|꽃집|꽃 화분', empty: '임대|점포 임대' }),
  ru: T({ deli: 'Гастроном|Продукты|Продукты|Мини-маркет', clothes: 'Одежда|Мода|Мужская одежда|Бутик', gifts: 'Подарки|Открытки и подарки|Сувениры', phones: 'Телефоны|Ремонт телефонов|Электроника', office: 'Путешествия|Налоги|Страхование|Недвижимость', tools: 'Хозтовары|Товары для дома|Краски и хозтовары', hair: 'Парикмахерская|Салон красоты|Стрижки', cafe: 'Кафе|Кофе|Пекарня|Чай', books: 'Книги|Букинист|Книги и открытки', spa: 'Маникюр|Красота|Маникюр и спа', shoes: 'Обувь|Ремонт обуви|Кроссовки', florist: 'Цветы|Цветы|Цветы и растения', empty: 'Аренда|Сдаётся магазин' }),
  hi: T({ deli: 'डेली|किराना|किराना स्टोर|मिनी मार्केट', clothes: 'कपड़े|फ़ैशन|पुरुष वस्त्र|बुटीक', gifts: 'उपहार|कार्ड और उपहार|स्मृति चिह्न', phones: 'मोबाइल|मोबाइल रिपेयर|इलेक्ट्रॉनिक्स', office: 'ट्रैवल|टैक्स सेवा|बीमा|प्रॉपर्टी', tools: 'हार्डवेयर|घरेलू सामान|पेंट और हार्डवेयर', hair: 'नाई|हेयर सैलून|हेयर कट', cafe: 'कैफ़े|कॉफ़ी|बेकरी|चाय', books: 'किताबें|पुरानी किताबें|किताबें और कार्ड', spa: 'नेल्स|ब्यूटी पार्लर|नेल्स और स्पा', shoes: 'जूते|जूता मरम्मत|स्नीकर्स', florist: 'फूल|फूलवाला|फूल और पौधे', empty: 'किराये पर|दुकान किराये पर' }),
  bn: T({ deli: 'ডেলি|মুদি দোকান|মুদি দোকান|মিনি মার্কেট', clothes: 'কাপড়|ফ্যাশন|পুরুষদের পোশাক|বুটিক', gifts: 'উপহার|কার্ড ও উপহার|স্মারক', phones: 'মোবাইল|মোবাইল মেরামত|ইলেকট্রনিক্স', office: 'ট্রাভেলস|ট্যাক্স সেবা|বীমা|রিয়েল এস্টেট', tools: 'হার্ডওয়্যার|গৃহস্থালি সামগ্রী|রং ও হার্ডওয়্যার', hair: 'সেলুন|হেয়ার সেলুন|চুল কাটা', cafe: 'ক্যাফে|কফি|বেকারি|চা', books: 'বই|পুরনো বই|বই ও কার্ড', spa: 'নেইলস|বিউটি পার্লার|নেইলস ও স্পা', shoes: 'জুতা|জুতা মেরামত|স্নিকার্স', florist: 'ফুল|ফুলের দোকান|ফুল ও গাছ', empty: 'ভাড়া হবে|দোকান ভাড়া হবে' }),
  es: T({ deli: 'Deli|Bodega|Abarrotes|Minimarket', clothes: 'Ropa|Moda|Ropa de Caballero|Boutique', gifts: 'Regalos|Tarjetas y Regalos|Recuerdos', phones: 'Celulares|Reparación de Celulares|Electrónica', office: 'Viajes|Impuestos|Seguros|Bienes Raíces', tools: 'Ferretería|Artículos del Hogar|Pinturas y Ferretería', hair: 'Barbería|Salón de Belleza|Cortes de Pelo', cafe: 'Café|Café|Panadería|Té', books: 'Libros|Libros Usados|Libros y Tarjetas', spa: 'Uñas|Belleza|Uñas y Spa', shoes: 'Zapatos|Reparación de Calzado|Tenis', florist: 'Flores|Floristería|Flores y Plantas', empty: 'Se Renta|Se Renta Local' }),
  it: T({ deli: 'Salumeria|Alimentari|Salumeria|Alimentari', clothes: 'Abbigliamento|Moda|Moda Uomo|Boutique', gifts: 'Regali|Regali|Souvenir', office: 'Viaggi|-|-|-', tools: 'Ferramenta|Casalinghi|Ferramenta', hair: 'Barbiere|Parrucchiere|Barbiere', cafe: 'Caffè|Caffè Espresso|Pasticceria|Gelateria', books: 'Libri|Libri Usati|Libreria', shoes: 'Calzature|Calzolaio|Calzature', florist: 'Fiori|Fiorista|Fiori e Piante' }),
}, LATIN = { es: 1, it: 1 };
// What a tall hanging board says in Chinatown and Koreatown, one sign under the other: the trade, never a name.
const HANGS = {
  zh: T({ deli: '雜貨', market: '超級市場', cafe: '茶餐廳|餅店|咖啡', food: '酒家|飯店|粥麵|點心|燒臘', bar: '酒吧', clothes: '時裝|服裝', gifts: '禮品', books: '書店', pharmacy: '藥房|參茸', bank: '銀行', hair: '髮廊|理髮', spa: '美容|美甲', laundry: '洗衣', wine: '酒莊', tools: '五金', phones: '手機|電器', office: '旅行社|保險|地產|會計', florist: '花店', shoes: '鞋店' }),
  ko: T({ deli: '식품', market: '마트', cafe: '카페|빵집|커피', food: '식당|한식|분식|갈비|냉면|순두부', bar: '주점|호프|노래방', pizza: '피자', clothes: '의류|패션', gifts: '선물', books: '서점', pharmacy: '약국', bank: '은행', hair: '미용실|헤어', spa: '네일|피부|사우나', laundry: '세탁', wine: '주류', tools: '철물', phones: '휴대폰', office: '여행사|보험|부동산|세무', florist: '꽃집', shoes: '신발' }),
};
const POOL = Object.fromEntries(Object.entries(HANGS).map(([t, v]) => [t, Object.values(v).flat()])), SIDES = {   // and what a small sign that hangs out over the sidewalk says elsewhere
  ru: T({ deli: 'Продукты', market: 'Гастроном', cafe: 'Кафе|Пекарня', food: 'Ресторан|Пельмени|Шашлык|Кафе', bar: 'Бар', pizza: 'Пицца', clothes: 'Одежда|Меха', gifts: 'Подарки', books: 'Книги', pharmacy: 'Аптека', bank: 'Банк', hair: 'Парикмахерская', spa: 'Маникюр|Салон красоты', laundry: 'Прачечная|Химчистка', wine: 'Вино', tools: 'Хозтовары', phones: 'Телефоны', office: 'Нотариус|Страхование|Путешествия', florist: 'Цветы', shoes: 'Обувь' }),
  hi: T({ deli: 'किराना', market: 'सुपर मार्केट', cafe: 'चाय|मिठाई', food: 'भोजनालय|रेस्टोरेंट|बिरयानी|चाट', bar: 'बार', pizza: 'पिज़्ज़ा', clothes: 'साड़ी|कपड़े', gifts: 'उपहार|गहने', books: 'किताबें', pharmacy: 'दवाख़ाना', bank: 'बैंक', hair: 'सैलून', spa: 'ब्यूटी पार्लर|मेहंदी', laundry: 'लॉन्ड्री', tools: 'हार्डवेयर', phones: 'मोबाइल', office: 'ट्रैवल|बीमा|टैक्स', florist: 'फूल', shoes: 'जूते' }),
  bn: T({ deli: 'মুদি দোকান', market: 'সুপার মার্কেট', cafe: 'চা|মিষ্টি', food: 'রেস্টুরেন্ট|বিরিয়ানি', bar: 'বার', pizza: 'পিৎজা', clothes: 'শাড়ি|কাপড়', gifts: 'উপহার|গহনা', books: 'বই', pharmacy: 'ফার্মেসি', bank: 'ব্যাংক', hair: 'সেলুন', spa: 'বিউটি পার্লার', laundry: 'লন্ড্রি', tools: 'হার্ডওয়্যার', phones: 'মোবাইল', office: 'ট্রাভেলস|বীমা|ট্যাক্স', florist: 'ফুল', shoes: 'জুতা' }),
  es: T({ deli: 'Bodega', market: 'Supermercado', cafe: 'Panadería|Café|Jugos', food: 'Restaurante|Comida|Tacos|Pollos|Empanadas|Arepas', bar: 'Bar|Cantina', pizza: 'Pizzería', clothes: 'Ropa|Novedades', gifts: 'Regalos|Joyería', books: 'Librería', pharmacy: 'Farmacia|Botánica', bank: 'Banco', hair: 'Barbería|Salón', spa: 'Uñas|Belleza', laundry: 'Lavandería', wine: 'Licores', tools: 'Ferretería', phones: 'Celulares', office: 'Envíos|Viajes|Impuestos|Seguros', florist: 'Flores', shoes: 'Zapatería' }),
  it: T({ deli: 'Salumeria', market: 'Alimentari', cafe: 'Caffè|Pasticceria|Gelateria', food: 'Ristorante|Trattoria|Osteria|Pizzeria', bar: 'Bar|Enoteca', pizza: 'Pizzeria', clothes: 'Moda', gifts: 'Regali', books: 'Libreria', pharmacy: 'Farmacia', bank: 'Banca', hair: 'Barbiere', wine: 'Enoteca|Vini', florist: 'Fiori', shoes: 'Calzature', tools: 'Ferramenta' }),
}, HUNG = [['b3150f', 'fff34d'], ['0f6b36', 'ffffff'], ['f6f2ea', 'b3150f'], ['16437e', 'ffffff'], ['f0c419', '9b1410'], ['141414', 'f0c419'], ['9b1410', 'ffffff']].map(p => p.map(c => new THREE.Color('#' + c)));
const along = (x, y, ax, ay, bx, by, d) => { const t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2))); return hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)) < d; };
/** Which tongue shops write beside English: Mulberry Street in Little Italy, the Chinatowns, 32nd Street in Koreatown, Brighton Beach Avenue, 74th Street and Roosevelt Avenue in Jackson Heights. The edges are rough, and nobody counted the real boards. */
const tongue = (x, y) => along(x, y, -4089, -1310, -3937, -977, 42) ? 'it' : chinese(x, y) ? 'zh' : along(x, y, -3202, 2043, -2838, 1799, 32) ? 'ko' : x > -1650 && x < -250 && y > -17130 && y < -16840 ? 'ru' : x > 4880 && x < 5040 && y > 1800 && y < 2150 ? 'hi' : along(x, y, 5040, 1865, 6850, 2143, 60) ? 'es' : '';

const MADE = { MATT: 0, PAINT: 1, METAL: 2, CLOTH: 3, WALL: 4, RIBS: 5, PICTURE: 6, LAMP: 7, STRIPES: 8, TILE: 9, LEAF: 10 }, { MATT, PAINT, METAL, CLOTH, WALL, RIBS, PICTURE, LAMP, STRIPES, TILE, LEAF } = MADE;
const CLOTHS = [[.03, .10, .06], [.20, .02, .03], [.02, .035, .10], [.025, .025, .028], [.36, .03, .02], [.03, .12, .09], [.16, .07, .03], [.30, .28, .24]], FRAMES = [[.022, .022, .024], [.022, .022, .024], [.30, .31, .32], [.045, .085, .065], [.15, .07, .035], [.035, .05, .09], [.42, .40, .35], [.10, .022, .02]];

/** Gathers the corners of one patch. Places are given as u, metres to the right seen from the street, y up, and o out of the wall. Fine parts are kept apart, so that they can be left out further away. */
class Pile {
  constructor() { this.core = []; this.fine = []; this.most = 0; this.clear(); this.grow(8192); }
  clear() { this.n = this.core.length = this.fine.length = 0; this.small = false; return this; }
  grow(most) { this.most = most; for (const [k, T, size] of [['P', Float32Array, 3], ['N', Float32Array, 3], ['C', Uint8Array, 4], ['E', Float32Array, 3], ['S', Float32Array, 2]]) { const old = this[k]; this[k] = new T(most * size); if (old) this[k].set(old); } }
  on(o) { Object.assign(this, o); return this; }   // where: (u, y, o) to a place; turn: a direction there; spot: whose distance counts
  /** A flat face, against the clock seen from where it faces. `tex`: for pictures, a place for each corner. `when` 1: only at night. */
  face(p, c, made, { tex, layer = 0, when = 0 } = {}) {
    const [a, b, d] = p, x = b[0] - a[0], y = b[1] - a[1], z = b[2] - a[2], X = d[0] - a[0], Y = d[1] - a[1], Z = d[2] - a[2], n = this.turn(y * Z - z * Y, z * X - x * Z, x * Y - y * X), l = hypot(...n) || 1, k = this.n, list = this.small ? this.fine : this.core;
    if (k + p.length > this.most) this.grow(this.most * 2); const { P, N, C, E, S } = this, up = abs(y * Z - z * Y) > .7 * l, along = abs(z * X - x * Z) > .7 * l; for (let i = 0; i < p.length; i++) {
      const q = p[i], v = this.n++, e = v * 3, w = this.where(...q); for (let m = 0; m < 3; m++) { P[e + m] = w[m]; N[e + m] = n[m] / l; C[v * 4 + m] = 255 * min(1, max(0, c[m])) ** (1 / 2.2) + .5; } C[v * 4 + 3] = made + 16 * when;
      E[e] = tex ? tex[i][0] : up ? q[2] : q[0]; E[e + 1] = tex ? tex[i][1] : !up && along ? q[2] : q[1]; E[e + 2] = layer; S[v * 2] = this.spot[0]; S[v * 2 + 1] = this.spot[1];
    }
    for (let i = 1; i < p.length - 1; i++) list.push(k, k + i, k + i + 1);
  }
  /** `not`: faces left out, L R left and right, T B top and bottom, F front. The back is never drawn. */
  box(u, U, y, Y, o, O, c, made, not = '', more) {
    const f = (k, ...p) => not.includes(k) || this.face(p, c, made, more);
    f('F', [u, y, O], [U, y, O], [U, Y, O], [u, Y, O]); f('L', [u, y, o], [u, y, O], [u, Y, O], [u, Y, o]); f('R', [U, y, O], [U, y, o], [U, Y, o], [U, Y, O]); f('T', [u, Y, O], [U, Y, O], [U, Y, o], [u, Y, o]); f('B', [u, y, o], [U, y, o], [U, y, O], [u, y, O]);
  }
  sheet(p, ...more) { this.face(p, ...more); const t = more[2]?.tex; this.face([...p].reverse(), more[0], more[1], t ? { ...more[2], tex: [...t].reverse() } : more[2]); }
  tube(path, r, n, c, made) {
    const rings = path.map((p, i) => { const a = path[max(0, i - 1)], b = path[min(path.length - 1, i + 1)], d = b.map((v, q) => v - a[q]), l = hypot(...d), t = d.map(v => v / l), s = abs(t[1]) > .9 ? [1, 0, 0] : [t[2], 0, -t[0]].map(v => v / hypot(t[0], t[2])), w = [t[1] * s[2] - t[2] * s[1], t[2] * s[0] - t[0] * s[2], t[0] * s[1] - t[1] * s[0]]; return Array.from({ length: n }, (_, q) => { const g = q / n * 2 * PI; return p.map((v, e) => v + r * (cos(g) * s[e] + sin(g) * w[e])); }); });
    for (let i = 1; i < rings.length; i++) for (let q = 0; q < n; q++) { const e = (q + 1) % n; this.face([rings[i - 1][q], rings[i - 1][e], rings[i][e], rings[i][q]], c, made); }
  }
  round(u, o, line, n, c, made) { for (let i = 1; i < line.length; i++) for (let q = 0; q < n; q++) { const g = [q, q + 1].map(v => v / n * 2 * PI), [r, y] = line[i - 1], [R, Y] = line[i], p = (g, r, y) => [u + r * cos(g), y, o - r * sin(g)]; this.face(r < .001 ? [p(g[0], r, y), p(g[1], R, Y), p(g[0], R, Y)] : R < .001 ? [p(g[0], r, y), p(g[1], r, y), p(g[0], R, Y)] : [p(g[0], r, y), p(g[1], r, y), p(g[1], R, Y), p(g[0], R, Y)], c, made); } }
  mesh(material) {
    const g = new THREE.BufferGeometry(); for (const [name, a, size] of [['position', this.P, 3], ['normal', this.N, 3], ['extra', this.E, 3], ['spot', this.S, 2], ['tint', this.C, 4]]) g.setAttribute(name, new THREE.BufferAttribute(a.slice(0, this.n * size), size));
    g.setIndex([...this.core, ...this.fine]); const m = new THREE.Mesh(lean(g), material); m.userData = { core: this.core.length, all: this.core.length + this.fine.length }; return m;
  }
}

const NEAR = `attribute vec2 spot; uniform float uNear; varying float vShown;`, GONE = `{ float gap = distance(cameraPosition.xz, (modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz); vShown = 1. - smoothstep(uNear * .87, uNear, gap); if (gap > uNear) gl_Position = vec4(2., 2., 2., 1.); }`;
const COVER = { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };   // fades by covering part of a pixel's samples, as in fronts.js
const MIRROR = `uniform vec3 uHaze, uSkyTop; vec3 reflected(vec3 r, float rough);`;

export class Shops {
  /** `fronts` and `signs` are those of City. */
  constructor(base, small, signs, fronts) {
    this.base = base; this.small = small; this.signs = signs; this.fronts = fronts; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.far = small ? 62 : 105; this.near = signs.near; fronts.shops = this.near; this.faces = 0; fronts.onshops = (k, rows) => { const [i, j] = k.split('_').map(Number); for (const p of this.cells.get(k)?.patches?.values() || []) if (p.meshes) this.drop(p); this.cells.set(k, { i, j, rows, patches: null }); };
    const t = this.rooms = { value: null }, flat = new THREE.DataArrayTexture(new Uint8Array(LAYERS.length * 4).fill(120), 1, 1, LAYERS.length); flat.needsUpdate = true; t.value = flat; const uniforms = { uLate: shared.uLate, uDay: shared.uDay, uHaze: shared.uHaze, uSkyTop: shared.uSkyTop, uNear: this.near, uRooms: t };
    this.solid = this.make(uniforms); this.glass = this.panes(uniforms); this.pool = this.light(uniforms); this.ink = signs.material({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 });
    this.shade = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide });
  }
  /** Where the walls of drawn buildings meet the ground, from icons() in city-worker.js; `lobby` are the ground floors that tools/icons/ground.py cut off, `names` the buildings. Both stay as they are: here only the numbers of the rows are sorted by square, first two for each wall, one from either side, then the ground floors. */
  ground(...lists) { return this.inLine = (this.inLine || Promise.resolve()).then(() => this.grounded(...lists)); }   // one list after the other: two at once lost each other's buildings
  async grounded(v, lobby = new Float32Array(0), names = [], plain = null) {
    if (!this.small) plain ||= new Float32Array(v.length); const old = this.walls; if (old) {   // the drawn buildings come in several parts, each with its own list: they add up, and the numbers of buildings move on
      const join = (a, b) => { const all = new Float32Array(a.length + b.length); all.set(a); all.set(b, a.length); return all; }, n = old.names.length; lobby = lobby.slice(); plain = plain?.slice(); for (let i = 11; i < lobby.length; i += 12) lobby[i] += n; for (let i = 1; i < (plain?.length || 0); i += 8) plain[i] += n;
      v = join(old.v, v); lobby = join(old.lobby, lobby); plain = plain && old.plain ? join(old.plain, plain) : null; names = [...old.names, ...names];
    }
    const rows = new Map(), two = v.length / 4, all = two + lobby.length / 12; for (let n = 0; n < all; n++) {
      if (n % 16000 === 15999) await breath(); const a = n < two ? v : lobby, q = n < two ? (n >> 1) * 8 : (n - two) * 12, turn = n < two && n & 1, long = a[q + 4], tx = turn ? -a[q + 2] : a[q + 2], ty = turn ? -a[q + 3] : a[q + 3], x = turn ? a[q] + a[q + 2] * long : a[q], y = turn ? a[q + 1] + a[q + 3] * long : a[q + 1];
      const k = floor((x + tx * long / 2) / CELL) + '_' + floor((y + ty * long / 2) / CELL), l = rows.get(k); if (l) l.push(n); else rows.set(k, [n]);
    }
    this.walls = { v, lobby, names, rows, plain }; for (const c of this.cells.values()) if (c.patches) { for (const p of c.patches.values()) if (p.meshes) this.drop(p); c.patches = null; }
  }
  /** The walls of drawn buildings in square i, j. */
  drawn(i, j) {
    const { v, lobby, names, rows, plain } = this.walls || {}, two = v?.length / 4, put = (x, y, tx, ty, long, high, tone, more, bare) => [x - i * CELL, y - j * CELL, tx, ty, long, min(4.6, high), 10, floor(x / 7 + y / 11) + .5, fract(x * .37 + y * .71), 2, ...tone, 3.5, 0, 0, 0, more, bare];
    return (rows?.get(i + '_' + j) || []).map(n => {
      if (n < two) { const q = (n >> 1) * 8, [x, y, tx, ty, long, r, g, b] = v.subarray(q, q + 8); const e = (n >> 1) * 8, bare = plain && !this.small && !(n & 1) ? { peak: plain[e], who: plain[e + 1], kind: plain[e + 2], bay: plain[e + 3], floor: plain[e + 4], glass: plain[e + 5] > .82 || plain[e + 7] > .5, low: plain[e + 6] } : undefined; return n & 1 ? put(x + tx * long, y + ty * long, -tx, -ty, long, 9, [r, g, b]) : put(x, y, tx, ty, long, 9, [r, g, b], undefined, bare); }   // bare: a wall that faces out and has no ground floor of its own, for ground-floors.js
      const q = (n - two) * 12, [x, y, tx, ty, long, r, g, b, high, bay, what, who] = lobby.subarray(q, q + 12); return put(x, y, tx, ty, long, high, [r, g, b], { high, bay, home: what & 1, clear: what & 2, who, number: /(?:^|\()(\d+(?:-\d+)?) [A-Z]/.exec(names[who])?.[1] });
    });
  }
  /** Unpack shops.webp: colours, and how far in things are, or what is clear, in alpha. */
  async load() {
    const n = LAYERS.length, W = this.small ? WIDE / 2 : WIDE, H = this.small ? HIGH / 2 : HIGH, out = new Uint8Array(W * H * 4 * n), top = ((n + 1) >> 1) * HIGH;
    await opened(this.base + 'shops.webp', W, H, async (image, g) => { for (let l = 0; l < n; l++) {
      g.drawImage(image, l % 2 * WIDE, (l >> 1) * HIGH, WIDE, HIGH, 0, 0, W, H); const v = g.getImageData(0, 0, W, H).data; g.drawImage(image, l % 4 * 256, top + (l >> 2) * 152, 256, 152, 0, 0, W, H); const a = g.getImageData(0, 0, W, H).data; for (let i = 0; i < v.length; i += 4) v[i + 3] = a[i + 1]; out.set(v, l * v.length); await new Promise(ok => setTimeout(ok));   // a little at a time, so that the map keeps moving
    } });
    const t = new THREE.DataArrayTexture(out, W, H, n); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = this.small ? 1 : 4; this.rooms.value.dispose(); this.rooms.value = handOver(t); this.changed = true;
  }

  // ---- What things are made of
  make(uniforms) {
    const m = new THREE.MeshLambertMaterial({ ...COVER });
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, uniforms, this.signs.glass); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec4 tint; attribute vec3 extra; varying vec4 vTint; varying vec3 vExtra; varying float vHigh; uniform float uDay; ${NEAR}`).replace('#include <project_vertex>', `#include <project_vertex>
        vTint = vec4(pow(tint.rgb / 255., vec3(2.2)), tint.a); vExtra = extra; vHigh = position.y; ${GONE} if (vTint.a > 15.5 && uDay > .5) gl_Position = vec4(2., 2., 2., 1.);`);
      s.fragmentShader = s.fragmentShader.replace('void main() {', HOLE + '\nvoid main() { window_();').replace('#include <common>', `#include <common>\nvarying vec4 vTint; varying vec3 vExtra; varying float vHigh, vShown; uniform float uDay; uniform highp sampler2DArray uRooms; ${MIRROR}
        float roll(vec2 p) { p = fract(p * vec2(.1031, .1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
        float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(roll(i), roll(i + vec2(1, 0)), f.x), mix(roll(i + vec2(0, 1)), roll(i + 1.), f.x), f.y); }`)
        .replace('#include <color_fragment>', `
          int made = int(mod(vTint.a + .5, 16.)); vec3 base = vTint.rgb, glow = vec3(0.); vec2 q = vExtra.xy; float px = max(length(dFdx(q)), length(dFdy(q))), clear = 1., shine = 0., fine = 1. - smoothstep(.006, .03, px);
          if (made == ${MATT}) base *= .88 + .24 * noise(q * 5.); else if (made == ${PAINT}) { shine = .16; base *= .90 + .16 * noise(q * vec2(2.3, .9)) + .10 * fine * noise(q * 60.); }
          else if (made == ${METAL}) { shine = .55; base *= .9 + .2 * noise(q * vec2(40., 1.5)) * fine; } else if (made == ${CLOTH} || made == ${STRIPES}) { if (made == ${STRIPES}) base = mix(base, vec3(.60, .58, .52), mix(step(.5, fract(q.x / .5)), .5, smoothstep(.1, .4, px))); base *= .86 + .22 * noise(q * vec2(1.3, 3.)); }
          else if (made == ${WALL}) { vec2 b = q / vec2(.21, .067); b.x += .5 * mod(floor(b.y), 2.); vec2 j = abs(fract(b) - .5); float brick = step(base.g / max(base.r, .001), .62), seam = max(step(.46, j.x), step(.40, j.y)); base = brick > .5 ? mix(base * (.72 + .5 * roll(floor(b))), base * .4 + .10, seam * (1. - smoothstep(.01, .035, px))) : base * (.84 + .2 * noise(q * 3.) + .14 * fine * noise(q * 70.)); }
          else if (made == ${RIBS}) { float f = fract(q.y / .078); base *= mix(1., .55 + .75 * smoothstep(0., .35, f) * smoothstep(1., .8, f), 1. - smoothstep(.015, .045, px)) * (.8 + .4 * noise(q * vec2(1.1, 5.))); base = mix(base, vec3(.13, .08, .05), .5 * smoothstep(.62, .9, noise(q * vec2(6., .8) + 7.))); shine = .12; if (vExtra.z > 0.) { vec4 t = texture(uRooms, vec3(fract(q.x / 5.2 + vExtra.z), 1. - q.y / 2.9, ${at.scrawl}.)); base = mix(base, t.rgb * .8, .85 * smoothstep(.3, .6, t.a) * step(q.y, 2.8) * step(.5, fract(sin(floor((q.x / 5.2 + vExtra.z) * 4.) * 12.7 + vExtra.z * 311.) * 437.5))); } }
          else if (made == ${PICTURE}) { vec4 t = texture(uRooms, vec3(q, floor(vExtra.z + .5))); base = t.rgb * 1.05; clear = smoothstep(.35, .65, t.a); if (clear < .05) discard; }
          else if (made == ${LAMP}) glow = base * mix(2.2, .5, uDay); else if (made == ${TILE}) { vec2 b = abs(fract(q / .15) - .5); base *= (.85 + .3 * roll(floor(q / .15))) * (1. - .4 * step(.47, max(b.x, b.y)) * (1. - smoothstep(.01, .03, px))); shine = .3; } else if (made == ${LEAF}) base *= .55 + .9 * noise(q * 30.);
          base *= mix(.74, 1., smoothstep(0., 1.4, vHigh)); vec3 own = base; diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = clear * vShown;`)
        .replace('#include <opaque_fragment>', `
          float night = 1. - uDay; if (night > 0.) outgoingLight += own * vec3(1., .72, .42) * night * (.09 + .10 * smoothstep(3.5, .5, vHigh) + .45 * max(-dot(normal, viewMatrix[1].xyz), 0.));   // lamps, and light from the windows, most of all under awnings
          if (shine > 0.) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz), r = reflect(v, n); float edge = pow(1. - max(dot(-v, n), 0.), 4.); outgoingLight = mix(outgoingLight, reflected(r, .5), clamp(shine * (.12 + .6 * edge), 0., 1.)); }
          outgoingLight += glow;
          #include <opaque_fragment>`);
    }; return m;
  }
  /** Glass with a room behind it. at: metres from the left edge of the window and up; box: its width and height, the room's picture, and that in the window or -1; door: its left edge and width, how far it is set back, and a number: under 1 the lights go out at night, + 2 the room mirrored. */
  panes(uniforms) {
    const m = new THREE.MeshLambertMaterial({ ...COVER });
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, uniforms, this.signs.glass); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec2 at; attribute vec4 box, door; attribute vec3 metal; varying vec2 vAt; varying vec4 vBox, vDoor; varying vec3 vMetal, vLook; ${NEAR}`)
        .replace('#include <project_vertex>', `#include <project_vertex>\nvAt = at; vBox = box; vDoor = door; vMetal = metal; vec3 to = (modelMatrix * vec4(position, 1.)).xyz - cameraPosition; vLook = vec3(dot(to, vec3(normal.z, 0., -normal.x)), to.y, -dot(to, normal)); ${GONE}`);
      s.fragmentShader = s.fragmentShader.replace('void main() {', HOLE + '\nvoid main() { window_();').replace('#include <common>', `#include <common>\nvarying vec2 vAt; varying vec4 vBox, vDoor; varying vec3 vMetal, vLook; varying float vShown; uniform float uDay, uLate; uniform highp sampler2DArray uRooms; ${MIRROR}
        const float STEPS = ${this.small ? 6 : 12}.; const vec2 ROOM = vec2(5.2, 3.0875); vec2 onto(vec3 p) { vec2 v = (p.xy - ROOM * .5) * 6. / (6. + p.z) / ROOM + .5; return vec2(v.x, 1. - v.y); }
        float wall = 0.; vec3 place = vec3(0.);   // whether the last look met a bare wall, and where it ended
        /** What a look into the room meets. p, d: from where and which way, x to the right, y up, z in. */
        vec4 look(vec3 p, vec3 d, float layer, vec2 dx, vec2 dy, float close) {
          vec3 inv = 1. / (d + vec3(1e-5)), far = max((vec3(0.) - p) * inv, (vec3(ROOM, 5.) - p) * inv); float t = max(min(far.x, min(far.y, far.z)), 0.); vec3 h = p + d * t; vec2 v = onto(h);
          if (close > .1) {   // walk along the look until the picture says that something stands in the way, then find where
            float a = 0., b = t, n = STEPS, more = t / n; bool met = false; for (float i = 1.; i <= n; i++) { vec3 q = p + d * (more * i); float over = q.z - textureLod(uRooms, vec3(onto(q), layer), 0.).a * 5.; if (over > .02 && over < d.z * more + .8) { a = more * (i - 1.); b = more * i; met = true; break; } }
            if (met) { for (int i = 0; i < 4; i++) { float m = (a + b) * .5; vec3 q = p + d * m; if (q.z > textureLod(uRooms, vec3(onto(q), layer), 0.).a * 5. + .02) b = m; else a = m; } h = p + d * b; v = onto(h); }   // what is far behind the thing in the picture is not hit: lamps and chairs are thin
          }
          place = h; wall = max(step(ROOM.x * .5 - .10, abs(h.x - ROOM.x * .5)), step(4.8, h.z)) * smoothstep(1.05, 1.08, h.y) * smoothstep(3.06, 3.0, h.y); return vec4(textureGrad(uRooms, vec3(v, layer), dx, dy).rgb, h.z);
        }
        float bar(float x, float half_, float w) { return 1. - smoothstep(half_ - w, half_ + w, abs(x)); }`)
        .replace('#include <color_fragment>', `
          vec2 dx = dFdx(vAt), dy = dFdy(vAt); float px = max(length(dx), length(dy)), close = 1. - smoothstep(.02, .05, px), w = max(px * .5, .002); vec3 d = normalize(vLook); d.z = max(d.z, .04); vec2 size = vBox.xy; float layer = floor(vBox.z + .5), show = floor(vBox.w + .5), turned = step(1.5, vDoor.w), late = fract(vDoor.w), seed = fract(late * 57.3);
          float fit = min(1., ROOM.x / size.x), rise = min(1., ROOM.y / size.y); vec3 go = vec3(d.x * fit, d.y * rise, d.z), from = vec3((vAt.x - size.x * .5) * fit + ROOM.x * .5, vAt.y * rise, 0.); if (turned > .5) { from.x = ROOM.x - from.x; go.x = -go.x; } vec2 gx = vec2(dx.x * fit, -dx.y * rise) / ROOM, gy = vec2(dy.x * fit, -dy.y * rise) / ROOM;
          float back = vDoor.z, inset = 0., pane = 1., dim = 1.; vec3 solid_ = vec3(0.); float hard = 0.; vec2 q = vAt;
          float side = .14, a = vDoor.x - side, b = vDoor.x + vDoor.y + side;
          if (back > .01 && vAt.x > a && vAt.x < b) {   // the door stands back from the street, between two panes
            float tx = ((d.x > 0. ? b : a) - vAt.x) / (abs(d.x) < 1e-4 ? 1e-4 : d.x), tz = back / d.z, ty = ((d.y > 0. ? 2.75 : 0.) - vAt.y) / (abs(d.y) < 1e-4 ? 1e-4 : d.y), t = min(tz, min(tx, ty)); vec3 h = vec3(vAt, 0.) + d * t; from += go * t; dim = .8;
            if (t == ty) { hard = 1.; vec2 c = abs(fract(h.xz / .3) - .5); solid_ = d.y > 0. ? vec3(.13, .12, .11) : mix(vec3(.16, .15, .14), vec3(.24, .23, .21), step(.5, fract(h.x / .6 + floor(h.z / .3) * .5))); solid_ *= .75; }
            else if (t == tx) { hard = max(max(1. - smoothstep(.44 - w, .44 + w, h.y), bar(h.y - 2.72, .05, w)), max(bar(h.z - .03, .03, w), bar(h.z - back, .05, w))); solid_ = vMetal * .8; inset = 1.; }
            else { float x = h.x - vDoor.x, y = h.y; hard = 1. - smoothstep(.07 - w, .07 + w, x) * (1. - smoothstep(vDoor.y - .07 - w, vDoor.y - .07 + w, x)) * smoothstep(.18 - w, .18 + w, y) * (1. - bar(y - 2.2, .05, w)) * (1. - smoothstep(2.66, 2.70, y)); solid_ = vMetal; float grip = bar(x - vDoor.y + .16, .014, w) * bar(y - 1.1, .28, w); hard = max(hard, grip); solid_ = mix(solid_, vec3(.5, .5, .48), grip); inset = 1.; }
          }
          vec4 room = look(from, go, layer, gx, gy, close); vec3 seen = room.rgb * mix(1., .72, room.a / 5. * uDay); float item = 0.; vec3 thing = vec3(0.);
          // The same picture makes many rooms: walls, floor and ceiling of another colour, warmer or cooler light, and other goods on the shelves.
          float two = fract(late * 913.7), three = fract(late * 5077.3); if (two > .5 && (${['deli', 'market', 'pharmacy', 'thrift'].map(n => `layer == ${at[n]}.`).join(' || ')})) seen = two > .75 ? seen.gbr : seen.brg;
          float bright = dot(seen, vec3(.3, .5, .2)), roof = smoothstep(2.98, 3.06, place.y) * (1. - smoothstep(.62, .9, bright)), under = 1. - smoothstep(.02, .06, place.y);
          seen *= mix(vec3(1.), seed < .16 ? vec3(.62, .17, .11) : seed < .30 ? vec3(.24, .36, .27) : seed < .42 ? vec3(.20, .30, .43) : seed < .56 ? vec3(.88, .62, .30) : seed < .70 ? vec3(.34, .31, .29) : seed < .86 ? vec3(.78, .66, .50) : vec3(.95, .90, .82), wall);
          seen *= mix(vec3(1.), two < .45 ? vec3(.16) : vec3(.72, .66, .58), roof) * mix(vec3(1.), three < .35 ? vec3(.62, .40, .25) : three < .6 ? vec3(.42, .41, .40) : vec3(.95), under) * mix(vec3(1.06, .92, .74), vec3(.95, .98, 1.), three * three);
          if (show > 0. && from.z < .1 && hard < 1.) { vec3 h = from + go * (.40 / d.z); if (h.x > .02 && h.x < ROOM.x - .02 && h.y > 0. && h.y < ROOM.y) { vec4 t = textureGrad(uRooms, vec3(onto(h), show), gx, gy); item = smoothstep(.35, .65, t.a); thing = t.rgb; } }
          float lit = mix(late < .17 ? .05 : mix(1., .10, uLate * step(late, .72)), 1., uDay); vec3 inside = seen * mix(1.18, .12, uDay) * lit; inside = mix(inside, thing * mix(.85 * max(lit, .12), .22, uDay), item); inside = mix(inside, solid_ * mix(.35, .45, uDay), hard) * dim; pane = 1. - hard;
          vec3 bent = d; bent.xy += (vec2(fract(sin(floor(vAt.x / 1.4) * 71.) * 91.), fract(sin(floor(vAt.x / 1.4) * 37.) * 57.)) - .5) * .03; float edge = pow(1. - clamp(d.z, 0., 1.), 4.); float gleam = (mix(.17, .27, uDay) + .70 * edge) * mix(.35, 1., pane) * mix(1., .55, inset);
          diffuseColor.rgb = mix(vec3(.03), thing * .34, item * uDay) + solid_ * hard * .5 * uDay; diffuseColor.a = vShown;`)
        .replace('#include <opaque_fragment>', 'vec3 out_ = normalize((vec4(normal, 0.) * viewMatrix).xyz), across = vec3(out_.z, 0., -out_.x), way_ = normalize(across * bent.x + vec3(0., bent.y, 0.) + out_ * d.z), mirror = reflected(way_, .06) * mix(1., mix(.28, 1., smoothstep(.2, .85, way_.y)), uDay); outgoingLight = mix(outgoingLight + inside, mirror, gleam);\n#include <opaque_fragment>');
    }; return m;
  }
  /** At night: light from the windows on the sidewalk. */
  light(uniforms) {
    return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uDay: uniforms.uDay, uNear: uniforms.uNear, uLate: uniforms.uLate }, vertexShader: `attribute vec3 way; attribute float late; uniform float uLate; varying vec3 vWay; varying float vOpen; ${NEAR} void main() { vWay = way; vOpen = 1. - .9 * uLate * step(late, .72); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); ${GONE} }`,
      fragmentShader: 'uniform float uDay; varying vec3 vWay; varying float vShown, vOpen; void main() { float s = min(vWay.x, vWay.z - vWay.x), k = smoothstep(-1.4, 1., s) * exp(-max(vWay.y - .8, 0.) * .42) * (1. - smoothstep(3., 5., vWay.y)); gl_FragColor = vec4(vec3(.46, .34, .19) * k * vShown * vOpen * (1. - uDay), 1.); }' });
  }

  // ---- Where shops are
  /** Divide the walls of a square among its shops: those with a name around their sign, others in between. */
  sort(c, names) {
    const near = new Map(), key = (x, y) => floor(x / 20) * 1e5 + floor(y / 20), patches = c.patches = new Map(), used = new Set(); for (const s of names) if (s.size < 2 && s.z < 5.5 && !this.signs.colours[s.colour]?.[0].equals(this.signs.colours[s.colour][1])) { const k = key(s.x, s.y); let l = near.get(k); if (!l) near.set(k, l = []); l.push(s); }
    const put = (x, y, v) => { const k = floor(x / PATCH) + '_' + floor(y / PATCH); let p = patches.get(k); if (!p) patches.set(k, p = { x: (floor(x / PATCH) + .5) * PATCH, y: (floor(y / PATCH) + .5) * PATCH, shops: [], signs: [] }); (v.text ? p.signs : p.shops).push(v); }, ox = c.i * CELL, oy = c.j * CELL;
    const own = this.drawn(c.i, c.j), many = c.rows.length / SHOP;   // walls of the buildings in icons.json, each taken once from either side: they have shops only where a name hangs, and the name says which side is out
    const doors = new Map(); for (const [x, y, tx, ty, long, , , , , , , , , , , , , l] of own) if (l && this.open?.(x + ox + tx * long / 2 - ty * 6.5, y + oy + ty * long / 2 + tx * 6.5) !== false && long > (doors.get(l.who)?.[0] || 3)) doors.set(l.who, [long, l]);   // the main entrance is on the longest wall with free space before it
    const fronts = new Map(), free = (X, Y, tx, ty, long) => [.25, .5, .75].every(f => this.open?.(X + tx * long * f - ty * 6.5, Y + ty * long * f + tx * 6.5) !== false); for (const w of own) { const bare = w[18]; if (bare && !doors.has(bare.who) && w[4] > (fronts.get(bare.who)?.[4] || 5) && free(w[0] + ox, w[1] + oy, w[2], w[3], w[4])) fronts.set(bare.who, w); }   // houses without a lobby: their entrance goes on the longest wall with a street before it
    for (let q = 0; q < many + own.length; q++) {
      const drawn = q >= many, [x, y, tx, ty, long, foot, high, face, seed, kind, r, g, b, C, shed, free_, tables, lobby, bare] = drawn ? own[q - many] : c.rows.subarray(q * SHOP, q * SHOP + SHOP), only = drawn && !lobby, X = x + ox, Y = y + oy, nx = -ty, ny = tx, mine = []; if (long < 1.5) continue;
      for (let a = floor((min(X, X + tx * long) - 1.5) / 20); a <= floor((max(X, X + tx * long) + 1.5) / 20); a++) for (let e = floor((min(Y, Y + ty * long) - 1.5) / 20); e <= floor((max(Y, Y + ty * long) + 1.5) / 20); e++) for (const s of near.get(a * 1e5 + e) || []) { const dx = s.x - X, dy = s.y - Y, t = dx * tx + dy * ty; if (!used.has(s) && abs(dx * nx + dy * ny) < 1.3 && t > .2 && t < long - .2 && cos(s.turn) * nx + sin(s.turn) * ny > .8) { used.add(s); mine.push([t, s]); } }
      mine.sort((a, b) => a[0] - b[0]); const parts = [], units = max(1, floor(long / 5.6 + .5)), unit = long / units, wall = { X, Y, tx, ty, nx, ny, foot, high, face, seed, kind, tone: [r, g, b], C, shed, free: free_, tables, units, unit, lobby }; let from = 0;
      const fill = (a, b) => { const gap = b - a; if (gap < .02 || only) return; if (lobby) { if (gap > .1 && this.open?.(X + tx * (a + b) / 2 + nx * 6.5, Y + ty * (a + b) / 2 + ny * 6.5) !== false) { const n = max(1, Math.round(gap / (long / max(1, Math.round(long / lobby.bay))))); for (let i = 0; i < n; i++) parts.push([a + gap * i / n, a + gap * (i + 1) / n, null, 'bay']); } return; } if (gap < .9 && parts.length) { parts.at(-1)[1] = b; return; } if (gap < 2.3) { parts.push([a, b, null, high > 6.5 && gap < 1.9 ? 'door' : 'shop']); return; } const n = max(1, Math.round(gap / 5.4)); for (let i = 0; i < n; i++) parts.push([a + gap * i / n, a + gap * (i + 1) / n, null, 'shop']); };
      mine.forEach(([t, s], i) => { const half = min(4.4, max(1.7, s.w / 2 + .3)), lo = max(i ? (mine[i - 1][0] + t) / 2 : 0, t - half, from), hi = min(i < mine.length - 1 ? (mine[i + 1][0] + t) / 2 : long, t + half); const a = lo - from < .9 ? from : lo, b = i === mine.length - 1 && long - hi < .9 ? long : hi; fill(from, a); parts.push([a, b, s, 'shop']); from = b; }); fill(from, long);
      if (bare && free(X, Y, tx, ty, long)) { const main = fronts.get(bare.who) === own[q - many], number = /(?:^|\()(\d+(?:-\d+)?) [A-Z]/.exec(this.walls.names[bare.who])?.[1], high_ = min(4.3, max(3, bare.floor)), w2 = { ...wall, plain: bare, lobby: { high: high_, bay: bare.bay, home: bare.peak < 60 && bare.low > .6 && hash(bare.who, 5, 9) < .5, clear: bare.glass, who: bare.who, number } }; const seen = {}; for (const [a, b, what] of groundFloor(long, parts.map(t => [t[0], t[1]]), bare, main, e => hash(face, seed * 91 + e, 17))) { const mid = (a + b) / 2, nr = min(units - 1, floor(mid / unit)); put(X + tx * mid, Y + ty * mid, { wall: w2, a, b, sign: null, what, nr, n: nr + .19 + (seen[nr] = (seen[nr] ?? -1) + 1) * .41 }); } }
      if (lobby && (doors.get(lobby.who)?.[1] === lobby || long > (lobby.home ? 30 : 50))) { let best = null; for (const t of parts) if (t[3] === 'bay' && t[1] - t[0] > 2.8 && (!best || abs(t[0] + t[1] - long) < abs(best[0] + best[1] - long) - .1)) best = t; if (best) best[3] = 'entrance'; }   // the entrance is in the middle, as far as signs leave room
      const seen = {}; for (const [a, b, sign, what] of parts) { const mid = (a + b) / 2; if (!sign && what === 'shop' && this.keepOut?.(X + tx * mid, Y + ty * mid, (b - a) / 2)) continue;   // public.js: no made-up shop where a public building has its door
        const nr = min(units - 1, floor(mid / unit)), n = nr + (seen[nr] = (seen[nr] ?? -1) + 1) * .37; put(X + tx * mid, Y + ty * mid, { wall, a, b, sign, what, nr, n }); }
    }
    for (const l of near.values()) for (const s of l) if (!used.has(s)) put(s.x, s.y, s);   // names on walls that have no shops as far as we know
  }

  // ---- One shop
  shop(k, v, p) {
    const { wall: w, a, b, nr, n } = v, W = b - a, F = w.foot, T = F - 1.24, luck = q => hash(n * 3.1 + q, w.face, q * 1.7 + 40), rnd = [11, 12, 13, 14, 17].map(q => hash(n, w.face, q)), [ra, rb, rd, re, fold] = rnd, where = (u, y, o) => [w.X + w.tx * (b - u) + w.nx * o - p.x, y, -(w.Y + w.ty * (b - u) + w.ny * o - p.y)], turn = (u, y, o) => [-w.tx * u + w.nx * o, y, w.ty * u - w.ny * o], mid = where(W / 2, 0, 0), spot = [mid[0], mid[2]];
    k.on({ where, turn, spot, small: false }); const N = turn(0, 0, 1);
    if (v.what === 'door') return this.entry(k, w, W, F, luck); if (GROUND[v.what]) return piece(k, v.what, W, w, luck, MADE);
    if (v.what === 'bay' || v.what === 'entrance') {
      const t = v.what === 'bay' && !w.shed && w.lobby && luck(52) < .5 && this.signs.letters.y < this.signs.letters.side * .8 && tongue(w.X, w.Y), pool = POOL[t];   // in Koreatown and Chinatown boards hang from every house, also from those with a lobby: made-up trades of the floors above
      if (pool) this.banner(k, p, pool[floor(luck(53) * pool.length)], HUNG[floor(luck(54) * HUNG.length)], W, w.lobby.high - .2, where, turn, spot, luck, 3.2, luck(55) < .5 ? .3 : W - .3);
      return this.bay(k, v, p, { W, luck, where, turn, spot, N });
    }
    if (w.lobby && w.lobby.high > F + .1) { k.box(0, W, F - .02, w.lobby.high, 0, .10, w.tone, WALL, 'B'); k.box(0, W, w.lobby.high - .22, w.lobby.high + .06, .10, .26, w.tone.map(c => c * 1.05), WALL, ''); }   // the wall over it, up to the first ledge
    const zone = tongue(w.X, w.Y);   // a street known for its own tongue also has its own awnings and goods outside (made up)
    const free = kinds => kinds[(floor(hash(w.face, 7, 3) * kinds.length) + floor(n * 3) * 5) % kinds.length], kind = v.sign ? kindOf(v.sign.text, this.signs.look(v.sign).trade, luck(1)) : free(UNNAMED), sign = v.sign || this.word(kind, luck, w), colours = sign && this.signs.colours[sign.colour], look = sign && this.signs.look(sign), [rooms, shows, outside] = KINDS[kind], room = rooms[floor(luck(2) * rooms.length)], show = kind === 'empty' ? '' : shows[floor(luck(3) * shows.length)], up = [0, 1, 0];
    const metal = FRAMES[kind === 'bank' || kind === 'pharmacy' || kind === 'phones' ? 2 : floor(re * 8)], back = colours ? [colours[0].r, colours[0].g, colours[0].b] : metal, pale = back[0] + back[1] + back[2] > 1.2, fascia = look?.made === 2 ? back : pale || luck(4) < .5 ? metal : back.map(c => c * .7 + .01), style = floor(luck(5) * 4), P = min(.34, W * .08), sill = show === 'figures' || show === 'shoes' ? .14 : show === 'seats' || room === 'bank' || room === 'phones' ? .16 : .44, dw = min(1.0, W * .4), L = P, R = W - P, inner = R - L;
    // Posts at the sides: the wall's own stone or brick, wood with a raised panel, or metal.
    const post = style < 2 ? WALL : PAINT, stone = style < 2 ? w.tone : metal, D = style < 2 ? .10 : .13; for (const [u, U] of [[0, P], [R, W]]) { k.small = false; k.box(u, U, 0, T, 0, D, stone, post, 'TB'); k.small = true; k.box(u - .0, U + .0, 0, .32, D, D + .03, stone.map(c => c * .8), post, 'B'); if (style === 2) k.box(u + .06, U - .06, .5, T - .2, D, D + .018, stone.map(c => c * 1.25 + .004), PAINT, ''); if (style === 1) k.box(u, U, T - .22, T, D, D + .035, w.tone.map(c => c * 1.05), WALL); }
    // The band the name is on, with a ledge over it.
    k.small = false; const boxed = fold < .34 && luck(6) < .45 && T > 2.6 && look && look.made < 2, covered = fold < .34 && T > 2.7 && w.free / 2 ** min(nr, 23) % 2 >= 1; k.box(0, W, T, T + 1.12, 0, .17, fascia, PAINT, 'T'); k.box(-.0, W, T + 1.10, T + 1.20, 0, .30, style < 2 ? w.tone.map(c => c * 1.05) : fascia.map(c => c * 1.1 + .01), style < 2 ? WALL : PAINT, '');
    k.small = true; k.box(0, W, T, T + .07, .17, .20, fascia.map(c => c * 1.3 + .008), PAINT, ''); k.box(0, W, T + 1.04, T + 1.10, .17, .24, fascia.map(c => c * 1.3 + .008), PAINT, 'T'); if (style === 3) for (let i = 0, m = max(2, floor(W / .55)); i < m; i++) k.box(W * (i + .5) / m - .035, W * (i + .5) / m + .035, T + .94, T + 1.04, .17, .23, fascia.map(c => c * 1.3 + .008), PAINT, 'T');
    // Window, door, frame. dx: the door's left edge. It lies on the other side than in facade.js, which counts from the right.
    let dx = ra < .4 ? R - dw - .10 : ra < .75 ? L + .10 : W / 2 - dw / 2; if (inner < dw + 1.1) dx = R - dw - .05; const deep = inner > 2.6 && luck(7) < .5 && T > 2.8 ? .92 : 0, G = .035, shut = rd < (v.sign ? .012 : .04) || kind === 'empty' && luck(8) < .45, late = rd < .17;
    const glass = { u0: L, u1: R, T, L, W: inner, room: at[room], show: show && kind !== 'bank' ? at[show] : -1, dx: dx - L, dw, deep, own: rd * .999 + (luck(9) < .5 ? 2 : 0), metal, G }; p.glass.push([where, N, spot, glass]);
    const bar = (u, U, y, Y, o = .085, not = '') => k.box(u, U, y, Y, G - .02, o, metal, METAL, not);
    if (!shut) {
      const doorL = dx - (deep ? .14 : .05), doorR = dx + dw + (deep ? .14 : .05); k.small = false; bar(L, R, T - .09, T); for (const [u, U] of [[L, doorL], [doorR, R]]) if (U - u > .25) {
        const m = max(1, Math.round((U - u) / 1.55)); k.small = false; const low = style === 0 ? TILE : style === 1 ? WALL : PAINT, tone = style === 0 ? [[.05, .05, .055], [.40, .38, .34], [.04, .10, .09]][floor(luck(10) * 3)] : style === 1 ? w.tone.map(c => c * .8) : metal; k.box(u, U, 0, sill - .04, 0, .10, tone, low, 'B'); bar(u, U, sill - .04, sill + .03, .13); k.small = true; bar(u, u + .05, sill, T, .085, 'TB'); bar(U - .05, U, sill, T, .085, 'TB'); for (let i = 1; i < m; i++) bar(u + (U - u) * i / m - .024, u + (U - u) * i / m + .024, sill, T, .085, 'TB'); if (T > 2.8) bar(u, U, 2.52, 2.58, .08); if (low === PAINT && sill > .3) for (let i = 0; i < m; i++) k.box(u + (U - u) * (i + .1) / m, u + (U - u) * (i + .9) / m, .10, sill - .10, .10, .115, tone.map(c => c * 1.3 + .004), PAINT, '');
      }
      k.small = true; if (!deep) { bar(dx - .05, dx + .02, 0, T, .09, 'TB'); bar(dx + dw - .02, dx + dw + .05, 0, T, .09, 'TB'); bar(dx, dx + dw, 2.18, 2.27); bar(dx + .02, dx + dw - .02, 0, .22, .075); bar(dx + .02, dx + .10, .2, 2.2, .075, 'TB'); bar(dx + dw - .10, dx + dw - .02, .2, 2.2, .075, 'TB'); const s = ra < .4 ? dx + .16 : dx + dw - .16; k.tube([[s, .78, .08], [s, .82, .14], [s, 1.38, .14], [s, 1.42, .08]], .014, 5, [.45, .45, .43], METAL); }
      else for (const u of [doorL, doorR]) bar(u - .03, u + .03, 0, T, .09, 'TB'); k.box(dx - .02, dx + dw + .02, 0, .03, .04, .30, [.10, .10, .10], METAL, 'B');
      // Paper on the glass.
      const note = (cell, u, y, h) => { const wide = h * .84, x = cell % 4 / 4, z = cell > 3 ? .5 : 0; k.face([[u, y, G + .008], [u + wide, y, G + .008], [u + wide, y + h, G + .008], [u, y + h, G + .008]], [1, 1, 1], PICTURE, { layer: at.papers, tex: [[x + .004, z + .496], [x + .246, z + .496], [x + .246, z + .004], [x + .004, z + .004]] }); }, eats = 'cafe food bar pizza'.includes(kind);
      const spots = [[L + .12, doorL - .1], [doorR + .1, R - .12]].filter(([u, U]) => U - u > .8); if (kind !== 'empty') { if (!deep) note(luck(11) < .5 ? 1 : 6, dx + dw / 2 - .13, 1.32, .30); if (eats && spots.length) note(luck(12) < .6 ? 0 : 7, spots[0][0], 1.05, .46); if ((kind === 'deli' || kind === 'bank') && spots.length) note(3, spots.at(-1)[1] - .45, 1.75, .5); if ((kind === 'clothes' || kind === 'shoes' || kind === 'tools') && luck(13) < .4 && spots.length) note(2, spots[0][0] + .1, 1.35, .72); if (luck(14) < .4 && spots.length) note(luck(15) < .5 ? 4 : 5, spots.at(-1)[1] - .62, 1.15, .6); }
      else for (const [u, U] of spots) { k.face([[u, sill, G + .008], [U, sill, G + .008], [U, 2.45, G + .008], [u, 2.45, G + .008]], [.42, .36, .27], MATT); if (luck(36) < .55 && sill < .9 && !this.small) posters((c, a, y, h) => { k.face([[a, y, G + .012], [a + h * .84, y, G + .012], [a + h * .84, y + h, G + .012], [a, y + h, G + .012]], [.92, .92, .92], PICTURE, { layer: at.papers, tex: [[c % 4 / 4 + .004, .996], [c % 4 / 4 + .246, .996], [c % 4 / 4 + .246, .504], [c % 4 / 4 + .004, .504]] }); }, u, U, luck); }   // paper over the windows, and posters on the paper
      if (kind !== 'empty' && kind !== 'bank' && spots.length && luck(16) < .55) { const s = spots[0], c = [new THREE.Color('#ff2a1c'), new THREE.Color('#2a7bff'), new THREE.Color('#ff5fa0')][floor(luck(17) * 2.4)], u = (s[0] + s[1]) / 2; this.signs.write(p.ink, 'OPEN', 6, (q, y, o) => where(u + q, 2.08 + y, G + .02 + o), N, { wide: .7, tall: .19, colour: c, glow: 1.4, spot: [...spot, -1] }); }
    }
    // Shutters: down in a few shops by day, in more of them at night.
    const roll = [[.30, .31, .32], [.22, .24, .26], [.34, .30, .24], [.12, .16, .15]][floor(luck(18) * 4)]; if (shut || late) k.small = false, k.box(L, R, 0, T, 0, .125, roll, RIBS, 'TB', { layer: luck(19) < .6 ? .1 + luck(20) * .8 : 0, when: shut ? 0 : 1 }); if (shut || late || luck(21) < .25) { k.small = false; k.box(L - .06, R + .06, T - .26, T + .04, 0, .36, roll.map(c => c * .9), RIBS, 'T'); k.small = true; for (const u of [L, R - .07]) k.box(u, u + .07, 0, T - .26, 0, .15, roll, METAL, 'TB'); }

    // The name.
    const S = [...spot, -1], flat = (u, y, o) => where(W / 2 + u, T + .58 + y, o); let named = false;
    if (sign && !(boxed && covered)) {
      const half = min(W / 2 - .12, max(sign.w / 2, W * .36)), h = .43, back3 = colours[0], glow = look.made === 1 ? .8 : .1, o = look.made === 1 ? .36 : .23; if (look.made < 2) { const q = back.map(c => c); k.small = false; if (look.made === 1) { k.box(W / 2 - half, W / 2 + half, T + .58 - h, T + .58 + h, .17, o - .004, [.20, .20, .21], METAL); } else k.box(W / 2 - half, W / 2 + half, T + .58 - h, T + .58 + h, .17, o - .004, q, PAINT); const t = 1 / this.signs.letters.side, e = look.made === 1 ? .03 : 0; p.ink.quad([flat(-half + e, -h + e, o), flat(half - e, -h + e, o), flat(half - e, h - e, o), flat(-half + e, h - e, o)], [t, t, t, t], N, back3, 1, glow, S);
        if (look.made === 0 && luck(22) < .6) for (const y of [-1, 1]) { const y0 = y * (h - .07), z = o + .004, m = half - .08, f = colours[1]; p.ink.quad([flat(-m, y0 - .008, z), flat(m, y0 - .008, z), flat(m, y0 + .008, z), flat(-m, y0 + .008, z)], [t, t, t, t], N, f, .9, glow, S); p.ink.quad([flat(y * m - .008, 1 - h - .5 + .0, z), flat(y * m + .008, 1 - h - .5, z), flat(y * m + .008, h - .07, z), flat(y * m - .008, h - .07, z)], [t, t, t, t], N, f, .9, glow, S); } }
      if (!v.sign && look.made < 2 && !this.small) board(this.signs, p.ink, sign.text, look, colours, kind, luck, flat, N, S, half, h, o); else this.signs.write(p.ink, sign.text, look.face, flat, N, { wide: half * 2 - .4, tall: look.made === 1 ? .56 : .50, colour: colours[1], glow: look.made ? 1 : .35, spot: S, off: look.made < 2 ? o + .006 : .18, thick: look.made === 2 && !this.small && v.sign ? .07 : 0 }); named = true;
      if (v.sign && look.made === 0 && luck(23) < .6) { k.small = true; const m = max(2, Math.round(W / 1.6)); for (let i = 0; i < m; i++) { const u = W * (i + .5) / m; k.tube([[u, T + 1.18, .22], [u, T + 1.40, .34], [u, T + 1.42, .56], [u, T + 1.30, .70]], .012, 4, [.03, .03, .03], METAL); k.round(u, .72, [[.10, T + 1.17], [.055, T + 1.26], [.02, T + 1.32]], 7, [.03, .03, .03], METAL); k.box(u - .05, u + .05, T + 1.165, T + 1.17, .67, .77, [1, .72, .42], LAMP, 'LRF'); } }
    }
    // Awnings: sloping cloth, or a box of cloth with the name on its front.
    if (covered) {
      k.small = false; const cloth = boxed ? back : zone === 'it' ? [[.02, .15, .06], [.30, .03, .03], [.60, .58, .52]][floor(fract(fold * 61) * 3)] : CLOTHS[floor(fold * 23.5)], made = !boxed && fract(fold * 97) < (zone === 'it' ? .7 : .4) ? STRIPES : CLOTH, u = .08, U = W - .08, out = 1.05, hi = boxed ? T + 1.02 : T + .08, front = boxed ? T + .62 : T - .50, low = boxed ? T - .12 : T - .74, dark = cloth.map(c => c * .5); k.face([[u, front, out], [U, front, out], [U, hi, .18], [u, hi, .18]], cloth, made); k.face([[u, hi - .02, .18], [U, hi - .02, .18], [U, front - .02, out - .01], [u, front - .02, out - .01]], dark, CLOTH); k.face([[u, low, out], [U, low, out], [U, front, out], [u, front, out]], cloth, made); k.face([[U, low, out - .01], [u, low, out - .01], [u, front, out - .01], [U, front, out - .01]], dark, CLOTH);
      for (const [x, s] of [[u, 1], [U, -1]]) k.sheet([[x, boxed ? low : front, .18], [x, boxed ? low : front, out], [x, front, out], [x, hi, .18]].filter((q, i) => boxed || i), cloth.map(c => c * .85), CLOTH); if (!boxed) { k.small = true; for (const x of [u + .02, U - .02]) k.tube([[x, low + .06, .1], [x, low + .06, out - .02]], .012, 4, [.4, .4, .4], METAL); }
      p.caster.push([where, [u, U, hi, front, low, out]]); if (sign && made !== STRIPES) { const f = boxed ? colours[1] : new THREE.Color('#f2eee2'); this.signs.write(p.ink, sign.text, look.face, (q, y, o) => where(W / 2 + q, (front + low) / 2 + y, out + .008 + o), N, { wide: W - .7, tall: boxed ? .44 : .125, colour: f, glow: boxed ? .55 : .05, spot: S }); }
    }
    p.caster.push([where, [0, W, T + 1.2, T + 1.2, T, .28]]); const room_ = w.C - 1.9, side = dx > W / 2 ? [P, dx - .4] : [dx + dw + .4, W - P];
    // A sign that stands out over the sidewalk.
    const t = zone, may = t && !w.shed && w.C > 2 && kind !== 'empty' && this.signs.letters.y < this.signs.letters.side * .8, sure = may && (!v.sign || look.trade !== 'chain' && WORDS.some(([r]) => r.test(v.sign.text))), base = max(F, (w.lobby?.high || 0) - .2);   // in some streets the hanging signs say a trade in the street's tongue (made up), not the shop's name
    const hangs = may && (w.lobby || w.high > F + 3.4) && HANGS[t] && (sure && HANGS[t][kind] || POOL[t]), says = sure && sign && w.high > F + 1.3 && SIDES[t === 'hi' && luck(51) < .45 ? 'bn' : t]?.[kind];   // in Chinatown and Koreatown the tall boards belong as often to the floors above, so any trade may hang there
    if (zone === 'it' && w.nx > .5 && !w.shed && w.high > 9.5 && luck(56) < .32) {   // Mulberry Street's garlands in green, white and red from house to house across the street; made up, and the street is taken as 15.2 m wide
      const u = W / 2, far = 15.2, n = 26, at_ = o => 7.9 - .55 * sin(PI * o / far), line = Array.from({ length: 14 }, (_, i) => [u, at_(.1 + i * (far - .2) / 13), .1 + i * (far - .2) / 13]); k.small = false; k.tube(line, .012, 3, [.05, .05, .05], MATT);
      for (let i = 0; i < n; i++) { const o = .5 + i * (far - 1) / (n - 1), y = at_(o) - .01; k.sheet([[u, y, o - .15], [u, y, o + .15], [u, y - .36, o]], [[.02, .22, .07], [.62, .60, .55], [.42, .03, .03]][i % 3], CLOTH); }
    }
    if (hangs && luck(52) < .55) this.banner(k, p, hangs[floor(luck(53) * hangs.length)], HUNG[floor(luck(54) * HUNG.length)], W, base, where, turn, spot, luck, w.lobby ? 3.2 : min(3.2, w.high - F - .7), luck(55) < .5 ? .3 : W - .3);
    else if (says && luck(24) < .7) this.blade(k, p, { text: says[floor(luck(53) * says.length)] }, look, colours, W, F, where, turn, spot, luck);
    else if (v.sign && !w.shed && w.high > 6.5 && luck(24) < .42 && w.C > 2) this.blade(k, p, sign, look, colours, W, F, where, turn, spot, luck);
    // What shops put outside.
    if (!w.tables && !shut && !(late && outside !== 'fruit') && w.C > 3 && kind !== 'empty') {
      k.small = false; if (outside === 'fruit' && side[1] - side[0] > 1.3 && luck(25) < (zone === 'zh' ? 1 : .75)) this.stand(k, side[0], side[1], min(1.05, room_), luck); else if (outside === 'flowers' || outside === 'fruit' && luck(26) < .5) { const n = min(6, floor((side[1] - side[0]) / .62)); for (let i = 0; i < n; i++) this.bunch(k, side[0] + .32 + i * .62, .36, floor(luck(i + 60) * 6), luck(i + 70)); }
      else if (outside === 'board' && luck(27) < .34 && room_ > .8) this.easel(k, side[0] + .6, min(1.1, room_), luck);
    }
    // Life at the door (shop-life.js): one of a delivery, crates, planters; and a queue at some places to eat.
    let pots = false;
    if (!this.small && !w.tables && !shut && !late && !w.shed && w.C > 3.4 && kind !== 'empty' && kind !== 'bank' && side[1] - side[0] > 1.5) {
      const r = luck(37), o = min(.95, room_ * .6), eats = 'deli market food pizza bar wine cafe'.includes(kind); k.small = true;
      if (eats && r < .10 && outside !== 'fruit' && outside !== 'flowers') { delivery(k, MADE, side[0] + .55 + (side[1] - side[0] - 1.1) * luck(38), o + .25, luck); } else if ((kind === 'deli' || kind === 'market' || kind === 'wine' || kind === 'bar') && r < .40 && outside !== 'fruit' || zone === 'zh' && (kind === 'gifts' || kind === 'tools' || kind === 'food') && r < .55) { crates(k, MADE, side[0] + .35, .34, luck); }
      else if ('food cafe spa hair clothes gifts florist'.includes(kind) && r > .70 && !deep && dx > P + .9 && dx + dw < W - P - .9 && outside !== 'flowers') { pots = true; planters(k, MADE, dx + dw / 2, dw, .30, luck); }
    }
    if (this.queue && !this.small && !pots && WAITS[kind] && !shut && w.C > 3.4 && luck(39) < WAITS[kind]) { const u = dx + dw / 2, way = dx > W / 2 ? -1 : 1; this.queue(kind, w.X + w.tx * (b - u - way * .7) + w.nx * .75, w.Y + w.ty * (b - u - way * .7) + w.ny * .75, -w.tx * way, -w.ty * way, luck(40)); }
    p.pools.push([where, spot, W, shut ? 0 : 1, late, rd]);
  }
  /** A word for the trade, for a board without a name. */
  word(kind, luck, w) {
    const of = PAINTED[kind] || 'shop', all = this.signs.trades.map((t, i) => t === of ? i : -1).filter(i => i >= 0), nth = floor(luck(31) * SPLIT[kind].length), [text, too] = SPLIT[kind][nth], room = this.signs.letters.y < this.signs.letters.side * .8, t = room ? tongue(w.X, w.Y) : '', both = t === 'zh'; if (!all.length) return null;
    const list = TONGUES[t === 'hi' && luck(51) < .45 ? 'bn' : t]?.[kind], own = list?.[nth] === '-' ? '' : list?.[nth], said = !own ? text : LATIN[t] ? luck(32) < .75 ? own : text : luck(32) < .3 ? own : luck(32) < .65 ? own + ' ' + text : text + ' ' + own;
    return { text: both ? luck(32) < .5 ? too + ' ' + text : text + ' ' + too : said, colour: all[floor(luck(33) * all.length)], w: 0, salt: floor(luck(34) * 40) };
  }
  /** A tall board that hangs out over the sidewalk, one sign under the other, as in Chinatown and Koreatown: a made-up word for the trade, never a name. */
  banner(k, p, word, [back, front], W, F, where, turn, spot, luck, room, u) {
    const marks = [...word].slice(0, 5), w = .33, one = min(.62, (room - .2) / marks.length), h = marks.length * one / 2 + .08, O = .30 + w, y = F + .45 + h, tone = [back.r, back.g, back.b], S = [...spot, -1], rim = [[-w, -h], [w, -h], [w, h], [-w, h]]; if (one < .3) return;
    k.small = false; for (const s of [-1, 1]) { k.face((s > 0 ? [...rim].reverse() : rim).map(([a, b]) => [u + s * .05, y + b, O + a]), tone, PAINT); const N = turn(s, 0, 0); marks.forEach((c, i) => this.signs.write(p.ink, c, 0, (q, e, o) => where(u + s * (.055 + o), y + ((marks.length - 1) / 2 - i) * one + e, O - s * q), N, { wide: w * 1.6, tall: one * .62, colour: front, glow: .7, spot: S })); }
    for (let i = 0; i < 4; i++) { const [a, b] = rim[i], [c, d] = rim[(i + 1) % 4]; k.face([[u - .05, y + b, O + a], [u + .05, y + b, O + a], [u + .05, y + d, O + c], [u - .05, y + d, O + c]].reverse(), tone.map(v => v * .7 + .01), PAINT); }
    k.small = true; for (const e of [y + h - .15, y - h + .15]) k.box(u - .012, u + .012, e - .012, e + .012, 0, O - w, [.02, .02, .02], METAL, '');
  }
  /** The door to the flats upstairs, between two shops. */
  entry(k, w, W, F, luck) {
    const T = F - 1.24, tone = [[.03, .035, .035], [.03, .08, .05], [.17, .03, .025], [.12, .06, .03], [.05, .08, .14]][floor(luck(1) * 5)], a = max(.16, W / 2 - .52), b = W - a, H = min(2.25, T - .3), trim = w.tone.map(c => c * .6 + .10); k.box(0, W, 0, F - .04, 0, .06, w.tone, WALL, 'B'); k.box(a - .10, b + .10, 0, H + .55, .06, .12, trim, PAINT, 'B'); k.box(a, b, .02, H, .12, .125, tone, PAINT, ''); k.box(a, b, H + .07, H + .45, .12, .125, [.03, .035, .04], METAL, ''); k.box(a - .16, b + .16, H + .55, H + .66, .06, .24, trim, PAINT, ''); k.box(a - .1, b + .1, 0, .10, .06, .42, [.20, .19, .18], MATT, 'B');
    k.small = true; for (const [y, Y] of [[.25, .95], [1.1, H - .15]]) k.box(a + .14, b - .14, y, Y, .125, .14, y > 1 ? [.04, .05, .06] : tone.map(c => c * 1.4 + .005), y > 1 ? METAL : PAINT, ''); k.box(b - .12, b - .07, .98, 1.12, .125, .17, [.5, .36, .12], METAL); k.box(b + .14, b + .24, 1.25, 1.55, .06, .085, [.4, .4, .39], METAL); k.box(W / 2 - .09, W / 2 + .09, H + .82, H + 1.02, .06, .20, [1, .76, .48], LAMP, '');
  }
  /** One bay of the ground floor of a tower: between piers a tall window into the lobby, a bank or a shop, or the entrance with its canopy. */
  bay(k, v, p, { W, luck, where, turn, spot, N }) {
    const { wall: w } = v, { high: H, home, clear, number } = w.lobby, door = v.what === 'entrance', S = [...spot, -1], tone = w.tone, by = m => tone.map(c => min(1, c * m)), own = q => hash(w.lobby.who * 1.7 + q, 3.1, q + .5), metal = clear && tone[0] < .12 ? tone : own(1) < .45 ? [.025, .025, .028] : own(1) < .7 ? [.10, .065, .035] : [.34, .35, .36];
    const P = clear ? .09 : max(.22, W * .13), top = H * (clear ? .93 : .80), D = clear ? .13 : .20, F = min(top, H > 5.6 ? 3.5 : top), up = top - F > 1.2 ? F + .32 : 0, L = P, R = W - P, bar = (u, U, y, Y, o = .085, not = '') => k.box(u, U, y, Y, .015, o, metal, METAL, not), made = clear ? METAL : WALL;
    k.small = false; for (const [u, U] of [[0, P], [R, W]]) k.box(u, U, 0, top, 0, D, tone, made, 'TB'); k.box(0, W, top, H - .24, 0, D, tone, made, 'TB'); k.box(0, W, H - .24, H + .08, 0, D + .14, by(1.06), made, ''); k.box(L, R, top - .1, top, .0, D - .02, by(.8), made, 'T');
    if (!clear) { k.small = true; for (const [u, U] of [[0, P], [R, W]]) { k.box(u, U + (u ? 0 : .04), 0, .62, D, D + .05, by(.72), WALL, 'B'); k.box(u, U, top - .34, top - .06, D, D + .05, by(1.06), WALL, ''); } k.box(0, W, top + (H - top) * .42, top + (H - top) * .42 + .07, D, D + .03, by(.9), WALL, ''); }
    if (!clear && own(7) < .4 && R - L > 1.6 && (R - L) / 2 < top - 2.3) {   // made up: on four of ten fronts of stone the openings of the ground floor end in round arches, with the wall filling the corners, a raised ring and a keystone
      const r = (R - L) / 2, C = W / 2, y0 = top - r, n = 8, o = D - .02, at_ = (i, q = r) => [C - q * Math.cos(Math.PI * i / n), y0 + q * Math.sin(Math.PI * i / n)]; k.small = false;
      for (let i = 0; i < n; i++) { const A = at_(i), B_ = at_(i + 1), left = i < n / 2; k.face(left ? [[...A, o], [...B_, o], [L, top, o]] : [[...B_, o], [R, top, o], [...A, o]], tone, WALL); k.face([[...A, .03], [...B_, .03], [...B_, o], [...A, o]], by(.55), WALL); k.face([[...A, o], [...B_, o], [...B_, .03], [...A, .03]], by(.55), WALL); }
      k.small = true; for (let i = 0; i < n; i++) { const A = at_(i), B_ = at_(i + 1), A2 = at_(i, r + .14), B2 = at_(i + 1, r + .14); k.face([[...A, D + .04], [...B_, D + .04], [...B2, D + .04], [...A2, D + .04]], by(1.08), WALL); } k.box(C - .11, C + .11, top - .06, min(H - .26, top + .26), D, D + .09, by(1.1), WALL, 'B');
    }
    if (door && !clear && own(8) < .6) {   // and at six of ten entrances a column of stone stands to either side of the doors; made up too
      const m_ = W > 5.5 && !home ? 4 : 2, dw_ = min(1.05, (R - L - .3) / m_), yc = home ? min(2.55, F - .5) : min(F - .36, 3.35); k.small = false;
      for (const x of [W / 2 - m_ * dw_ / 2 - .32, W / 2 + m_ * dw_ / 2 + .32]) if (x > L + .22 && x < R - .22 && yc > 2.2) { k.round(x, D + .26, [[.21, 0], [.21, .28], [.165, .34], [.15, yc - .3], [.2, yc - .22], [.21, yc - .2], [.21, yc]], 10, by(1.04), WALL); }
      const xa = W / 2 - m_ * dw_ / 2 - .32, xb = W - xa; if (xa > L + .22 && yc > 2.2) k.box(xa - .25, xb + .25, yc, yc + .2, D, D + .5, by(1.04), WALL, 'B');
    }
    const kind = door ? 'lobby' : home ? luck(1) < .7 ? 'flat' : 'shop' : luck(1) < .30 ? 'lobby' : luck(1) < .40 ? 'bank' : luck(1) < .55 ? 'dark' : 'shop', trade = UNNAMED[(floor(own(4) * UNNAMED.length) + floor(v.n * 3) * 5) % UNNAMED.length], [rooms, shows] = KINDS[trade], room = kind === 'shop' ? rooms[floor(luck(3) * rooms.length)] : kind === 'bank' ? 'bank' : kind === 'dark' ? 'empty' : 'office', show = kind === 'shop' && trade !== 'empty' ? shows[floor(luck(4) * shows.length)] : kind === 'flat' ? 'plants' : '', sill = door ? 0 : kind === 'flat' ? .9 : clear ? .12 : .38, dark = !door && luck(5) < .14 ? .1 : .6 + .39 * luck(6);   // an entrance is lit all night
    const pane = (T, from, room_, show_) => p.glass.push([where, N, spot, { u0: L, u1: R, T, L, W: R - L, room: at[room_], show: show_ ? at[show_] : -1, dx: 0, dw: 0, deep: 0, own: dark + (luck(7) < .5 ? 2 : 0), metal, G: .035, up: from }]); pane(F, 0, room, show); if (up) { pane(top - up, up, luck(10) < .55 ? 'empty' : 'office', ''); k.small = false; bar(L, R, F - .02, up + .02, .12); }
    // Frames.
    const n = max(1, Math.round((R - L) / (clear ? 1.6 : 1.9))), step = (R - L) / n; k.small = false; if (sill) k.box(L, R, 0, sill, .015, kind === 'flat' ? .10 : .12, clear || kind === 'shop' ? metal : by(.8), clear || kind === 'shop' ? METAL : WALL, 'B'); if (!up) bar(L, R, top - .16, top - .08); k.small = true; for (let i = 0; i <= n; i++) { const u = L + i * step, a = max(L, u - .03), b = min(R, u + .03); if (!door || i < 1 || i > n - 1) bar(a, b, sill, F, .08, 'TB'); if (up) bar(a, b, up, top, .08, 'TB'); } if (F > 3 && !door) bar(L, R, 2.55, 2.61, .08);
    p.pools.push([where, spot, W, 1, dark < .17]);
    if (!door) {
      if (kind === 'shop' && luck(8) < .3 && F > 2.8) { k.small = false; const c = CLOTHS[floor(own(2) * 6)], u = L - .05, U = R + .05, hi = F - .05, front = F - .75, low = front - .24, out = D + .95; k.face([[u, front, out], [U, front, out], [U, hi, D], [u, hi, D]], c, CLOTH); k.face([[u, low, out], [U, low, out], [U, front, out], [u, front, out]], c, CLOTH); k.face([[U, low, out - .01], [u, low, out - .01], [u, front, out - .01], [U, front, out - .01]], c.map(v => v * .5), CLOTH); k.face([[u, hi - .02, D], [U, hi - .02, D], [U, front - .02, out - .01], [u, front - .02, out - .01]], c.map(v => v * .5), CLOTH); p.caster.push([where, [u, U, hi, front, low, out]]); }
      return;
    }
    // Two or more doors of glass in a frame of metal, with long handles.
    const m = W > 5.5 && !home ? 4 : 2, dw = min(1.05, (R - L - .3) / m), a = W / 2 - m * dw / 2, B = W / 2 + m * dw / 2, high = min(2.5, F - .3), brass = own(3) < .5 ? [.42, .29, .10] : [.45, .45, .44]; k.small = false; bar(L, R, high, high + .12, .12); for (const u of [a - .06, B]) bar(u, u + .06, 0, F, .12, 'TB'); k.small = true;
    for (let i = 0; i < m; i++) { const u = a + i * dw; bar(u + .01, u + dw - .01, .01, .28, .085); bar(u + .01, u + dw - .01, high - .10, high, .085); for (const x of [u + .01, u + dw - .08]) bar(x, x + .07, .28, high - .1, .085, 'TB'); const x = i % 2 ? u + .15 : u + dw - .15; k.tube([[x, .75, .085], [x, .8, .15], [x, 1.65, .15], [x, 1.7, .085]], .016, 5, brass, METAL); } k.box(a, B, 0, .03, .03, 1.3, [.05, .05, .055], MATT, 'B');
    if (home) {   // the cloth canopy of an apartment house, out to the curb on two poles
      const c = CLOTHS[floor(own(2) * 3.99)], h = min(1.35, W / 2 - .1), u = W / 2 - h, U = W / 2 + h, lo = min(2.55, F - .5), hi = lo + .42, ridge = hi + .38, out = 3.3, C = W / 2; k.small = false; for (const [x, s] of [[u, 1], [U, -1]]) { k.sheet(s > 0 ? [[x, lo, 0], [x, lo, out], [x, hi, out], [x, hi, 0]] : [[x, lo, out], [x, lo, 0], [x, hi, 0], [x, hi, out]], c, CLOTH); k.sheet(s > 0 ? [[x, hi, 0], [x, hi, out], [C, ridge, out], [C, ridge, 0]] : [[x, hi, out], [x, hi, 0], [C, ridge, 0], [C, ridge, out]], c.map(v => v * 1.1), CLOTH); }
      k.face([[u, lo, out], [U, lo, out], [U, hi, out], [C, ridge, out], [u, hi, out]], c, CLOTH); k.small = true; for (const x of [u + .06, U - .06]) k.tube([[x, 0, out - .08], [x, hi, out - .08]], .035, 8, brass, METAL); p.caster.push([where, [u, U, hi, hi, lo, out]]);
      if (number) this.signs.write(p.ink, number, 2, (q, y, o) => where(C + q, (lo + hi) / 2 + .02 + y, out + .01 + o), N, { wide: h * 1.7, tall: .30, colour: new THREE.Color('#efe9da'), glow: .1, spot: S });
    } else {   // a flat canopy of metal with lamps in it
      const y = min(F - .36, 3.35), u = L - .1, U = R + .1, out = 2.1; k.small = false; k.box(u, U, y, y + .34, 0, out, metal, METAL, ''); k.small = true; for (let i = 0, q = max(2, Math.round((U - u) / 1.1)); i < q; i++) { const x = u + (U - u) * (i + .5) / q; k.box(x - .09, x + .09, y - .012, y, out * .5 - .09, out * .5 + .09, [1, .82, .58], LAMP, 'T'); } p.caster.push([where, [u, U, y + .34, y + .34, y, out]]);
      if (number) this.signs.write(p.ink, number, 0, (q, e, o) => where(W / 2 + q, y + .36 + .26 + e, out - .16 + o), N, { wide: W * .7, tall: .46, colour: new THREE.Color(metal[0] < .12 ? '#d8d6cf' : '#26272a'), glow: .3, spot: S, thick: this.small ? 0 : .05 });
    }
    if (luck(9) < .75 && a - L > .1) for (const x of [max(.42, a - .75), min(W - .42, B + .75)]) { k.small = false; const o = D + .55, c = own(4) < .5 ? [.05, .05, .055] : [.36, .34, .30]; k.box(x - .34, x + .34, 0, .62, o - .34, o + .34, c, MATT, 'B'); k.round(x, o, [[.30, .60], [.42, .92], [.34, 1.25], [.001, 1.45]], 7, [.045, .11, .03], LEAF); }
  }
  /** A sloping stand of fruit, in wooden boxes. */
  stand(k, a, b, deep, luck) {
    const n = max(1, floor((b - a) / 1.05)), w = (b - a) / n; for (let i = 0; i < n; i++) { const u = a + i * w + .02, U = a + (i + 1) * w - .02, c = floor(luck(i + 80) * 5), s = c / 5, tex = (t, T) => [[s + .003, T], [s + .197, T], [s + .197, t], [s + .003, t]]; k.box(u, U, 0, .46, .12, deep, [.20, .13, .07], MATT, 'BT'); k.face([[u, .52, deep], [U, .52, deep], [U, .78, deep / 2 + .1], [u, .78, deep / 2 + .1]], [1, 1, 1], PICTURE, { layer: at.fruit, tex: tex(.01, .49) }); k.face([[u, .80, deep / 2 + .1], [U, .80, deep / 2 + .1], [U, 1.12, .14], [u, 1.12, .14]], [1, 1, 1], PICTURE, { layer: at.fruit, tex: tex(.51, .99) }); k.box(u, U, .44, .56, deep, deep + .025, [.36, .24, .13], MATT, 'B'); for (const x of [i ? null : u, i < n - 1 ? null : U]) if (x !== null) k.sheet([[x, .46, .12], [x, .46, deep], [x, .53, deep], [x, 1.12, .13]], [.30, .20, .11], MATT); k.small = true; k.box(U - .32, U - .10, .60, .78, deep + .026, deep + .03, [.75, .72, .60], MATT); k.small = false; }
  }
  /** Cut flowers in a bucket. */
  bunch(k, u, o, which, turn) {
    const x = which / 6, size = .5 + turn * .12, c = [1, 1, 1]; for (const g of [turn * 3, turn * 3 + PI / 2]) { const du = cos(g) * size * .5, d = sin(g) * size * .5 * .8; k.sheet([[u - du, .02, o - d], [u + du, .02, o + d], [u + du, 1.28 * size / .5 * .72, o + d], [u - du, 1.28 * size / .5 * .72, o - d]], c, PICTURE, { layer: at.flowers, tex: [[x, 1], [x + 1 / 6, 1], [x + 1 / 6, .2], [x, .2]] }); }
    k.round(u, o, [[.12, 0], [.155, .32]], 9, [.06, .08, .075], PAINT);
  }
  /** A folding board with the day's menu. */
  easel(k, u, o, luck) {
    const w = .31, ink = [.02, .022, .022], wood = [.22, .12, .06]; for (const s of [-1, 1]) { const y = 1.05, at_ = (x, h) => [u + x * -s, h, o + s * (.26 * (1 - h / y) + .02)]; k.face([at_(w, .12), at_(-w, .12), at_(-w, y), at_(w, y)].map(q => q), ink, PAINT); k.small = true; for (const [x, X, h, H] of [[-w, w, .10, .15], [-w, w, y - .05, y], [-w, -w + .05, 0, y], [w - .05, w, 0, y]]) k.face([at_(X, h), at_(x, h), at_(x, H), at_(X, H)].map(([a, b, c]) => [a, b, c + s * .012]), wood, MATT); for (let i = 0; i < 6; i++) { const h = .84 - i * .1, l = .10 + .12 * luck(i + 90); k.face([at_(l, h), at_(-l, h), at_(-l, h + .022), at_(l, h + .022)].map(([a, b, c]) => [a, b, c + s * .006]), i ? [.6, .58, .5] : [.7, .45, .12], MATT); } k.small = false; }
  }
  blade(k, p, sign, look, colours, W, F, where, turn, spot, luck) {
    const u = luck(28) < .5 ? .4 : W - .4, round = luck(29) < .4, words = sign.text.split(' '), h = round ? .40 : .30, w = round ? .40 : min(.62, .3 + sign.text.length * .03), O = .22 + w, y = F + .62, back = colours[0], tone = [back.r, back.g, back.b], t = 1 / this.signs.letters.side, S = [...spot, -1], lines = []; for (const q of words) if (lines.length && (lines.at(-1) + ' ' + q).length < 11) lines[lines.length - 1] += ' ' + q; else lines.push(q); lines.length = min(lines.length, 3);
    k.small = false; const rim = round ? Array.from({ length: 20 }, (_, i) => [cos(i / 20 * 2 * PI) * w, sin(i / 20 * 2 * PI) * h]) : [[-w, -h], [w, -h], [w, h], [-w, h]];
    for (const s of [-1, 1]) { k.face((s > 0 ? [...rim].reverse() : rim).map(([a, b]) => [u + s * .045, y + b, O + a]), tone, PAINT); const N = turn(s, 0, 0), one = min(h * 1.5 / lines.length, .26); lines.forEach((text, i) => this.signs.write(p.ink, text, look.face, (q, e, o) => where(u + s * (.05 + o), y + ((lines.length - 1) / 2 - i) * one * 1.12 + e, O - s * q), N, { wide: w * (round ? 1.5 : 1.75), tall: one * .72, colour: colours[1], glow: look.made ? .8 : .2, spot: S })); }
    for (let i = 0; i < rim.length; i++) { const [a, b] = rim[i], [c, d] = rim[(i + 1) % rim.length]; k.face([[u - .045, y + b, O + a], [u + .045, y + b, O + a], [u + .045, y + d, O + c], [u - .045, y + d, O + c]].reverse(), tone.map(v => v * .7 + .01), PAINT); } k.small = true; const top = y + h + .10; k.tube([[u, top, 0], [u, top, O + w * .8]], .016, 5, [.02, .02, .02], METAL); for (const o of [O - w * .55, O + w * .55]) k.box(u - .006, u + .006, y + h * .8, top, o - .006, o + .006, [.02, .02, .02], METAL, 'TB'); k.box(u - .05, u + .05, top - .2, top + .1, 0, .025, [.02, .02, .02], METAL);
  }

  // ---- Patches
  build(p) {
    const k = this.pile ? this.pile.clear() : this.pile = new Pile(); p.ink = new Flat(); p.glass = []; p.pools = []; p.caster = []; for (const v of p.shops) this.shop(k, v, p); const t = 1 / this.signs.letters.side;
    for (const s of p.signs) {   // names alone
      const nx = cos(s.turn), ny = sin(s.turn), n = [nx, 0, -ny], [back, front] = this.signs.colours[s.colour], L = this.signs.look(s), half = s.w / 2, h = .45, S = [s.x - p.x, -(s.y - p.y), -1], q = (u, y, o) => [s.x - p.x - ny * u + nx * o, s.z + y, -(s.y - p.y + nx * u + ny * o)], o = L.made === 1 ? .2 : .08; k.on({ where: q, turn: (u, y, o) => [-ny * u + nx * o, y, -(nx * u + ny * o)], spot: S.slice(0, 2), small: false });
      if (L.made < 2) { k.box(-half, half, -h, h, 0, o - .004, L.made ? [.2, .2, .21] : [back.r, back.g, back.b], L.made ? METAL : PAINT); p.ink.quad([q(-half, -h, o), q(half, -h, o), q(half, h, o), q(-half, h, o)], [t, t, t, t], n, back, 1, L.made ? .8 : .1, S); } else p.ink.quad([q(-half, -h, .03), q(half, -h, .03), q(half, h, .03), q(-half, h, .03)], [t, t, t, t], n, back, 1, .1, S);
      this.signs.write(p.ink, s.text, L.face, q, n, { wide: s.w - .35, tall: .5, colour: front, glow: L.made ? 1 : .3, spot: S, off: o + .006, thick: L.made === 2 && !this.small ? .06 : 0 });
    }
    const all = p.meshes = [], add = (m, order, receive = !this.small) => { m.position.set(p.x, 0, -p.y); m.renderOrder = order; m.receiveShadow = receive; m.updateMatrixWorld(); all.push(m); this.object.add(m); m.geometry.computeBoundingSphere(); return m; };
    p.solid = add(k.mesh(this.solid), -39.5); p.words = add(p.ink.mesh(this.ink), 2); p.count = k.core.length / 3 + k.fine.length / 3 + p.ink.I.length / 3;
    if (p.glass.length) {
      const P = [], N = [], A = [], B = [], D = [], M = [], S = [], I = []; for (const [where, n, spot, g] of p.glass) { const q = P.length / 3; for (const [u, y] of [[g.u0, 0], [g.u1, 0], [g.u1, g.T], [g.u0, g.T]]) { P.push(...where(u, y + (g.up || 0), g.G)); N.push(...n); A.push(u - g.L, y); B.push(g.W, g.T, g.room, g.show); D.push(g.dx, g.dw, g.deep, g.own); M.push(...g.metal); S.push(...spot); } I.push(q, q + 1, q + 2, q, q + 2, q + 3); }
      const g = new THREE.BufferGeometry(); for (const [name, a, n] of [['position', P, 3], ['normal', N, 3], ['at', A, 2], ['box', B, 4], ['door', D, 4], ['metal', M, 3], ['spot', S, 2]]) g.setAttribute(name, new THREE.Float32BufferAttribute(a, n)); g.setIndex(I); add(new THREE.Mesh(g, this.glass), -39.4);
    }
    if (p.pools.length) { const P = [], W = [], S = [], I = [], L = []; for (const [where, spot, w, on, late, rd] of p.pools) { if (!on || late) continue; const q = P.length / 3; for (const [u, o] of [[-1.5, 0], [w + 1.5, 0], [w + 1.5, 5], [-1.5, 5]]) { P.push(...where(u, .035, o)); W.push(u, o, w); S.push(...spot); L.push(rd); } I.push(q, q + 2, q + 1, q, q + 3, q + 2); } if (I.length) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('way', new THREE.Float32BufferAttribute(W, 3)); g.setAttribute('spot', new THREE.Float32BufferAttribute(S, 2)); g.setAttribute('late', new THREE.Float32BufferAttribute(L, 1)); g.setIndex(I); p.pool = add(new THREE.Mesh(g, this.pool), 1, false); } }
    if (p.caster.length) { const P = [], I = []; for (const [where, [u, U, hi, front, low, out]] of p.caster) { const q = P.length / 3; for (const [a, y, o] of [[u, hi, .05], [U, hi, .05], [U, front, out], [u, front, out], [U, low, out], [u, low, out]]) P.push(...where(a, y, o)); I.push(q, q + 1, q + 2, q, q + 2, q + 3, q + 3, q + 2, q + 4, q + 3, q + 4, q + 5); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); const m = add(new THREE.Mesh(g, this.shade), -39.6, false); m.castShadow = true; }   // awnings and ledges, for their shadows only
    p.ink = p.glass = p.pools = p.caster = null; this.changed = true;
  }
  drop(p) { for (const m of p.meshes) { this.object.remove(m); m.geometry.dispose(); } p.meshes = p.pool = null; }
  /** Build what has come near, a patch at a time, and drop what is far. `most`: the share of detail a slow device can take. */
  update(D, on, most = 1) {
    const e = this.fronts.eye?.position; this.object.visible = on && D < 700 && !!e && e.y < 160; if (!this.object.visible) { this.near.value = 0; return; } if (!this.loading) this.loading = this.load().catch(err => { console.warn('Shops did not load', err); });
    const x = e.x, y = -e.z, far = this.far * max(.5, most), reach = far + 25; let todo = 0, gone = [], ready = true; this.faces = 0;
    for (const [k, c] of this.cells) {
      const gap = hypot(max(c.i * CELL - x, 0, x - (c.i + 1) * CELL), max(c.j * CELL - y, 0, y - (c.j + 1) * CELL)); if (this.fronts.cells?.has(k) === false) { if (c.patches) for (const p of c.patches.values()) if (p.meshes) this.drop(p); this.cells.delete(k); continue; } if (gap > reach) { if (c.patches) for (const p of c.patches.values()) if (p.meshes) gone.push([1e9, p]); continue; }
      if (!c.patches) { const names = /_m$/.test(k) ? [] : this.signs.names(k); if (!names) { ready = false; continue; } this.sort(c, names); }
      for (const p of c.patches.values()) { const d = hypot(p.x - x, p.y - y) - 36; if (d < reach) { if (!p.meshes) { if (todo++) continue; this.build(p); } this.faces += p.count; const fine = d < (this.small ? 22 : 48), u = p.solid.userData; p.solid.geometry.setDrawRange(0, fine ? u.all : u.core); if (p.pool) p.pool.visible = shared.uDay.value < .95; for (const m of p.meshes) if (m !== p.pool) m.visible = true; } else if (p.meshes) { for (const m of p.meshes) m.visible = false; gone.push([d, p]); } }
    }
    if (gone.length > 24) { gone.sort((a, b) => b[0] - a[0]); for (const [, p] of gone.slice(0, gone.length - 24)) this.drop(p); }
    this.waiting = todo > 1 || !ready || this.rooms.value.image.width < 2; if (this.waiting) this.changed = true; this.near.value = this.cells.size && ready && todo < 2 && this.rooms.value.image.width > 1 ? far : this.cells.has(floor(x / CELL) + '_' + floor(y / CELL)) ? this.near.value : 0;   // the flat ones stay until these are there
  }
}
