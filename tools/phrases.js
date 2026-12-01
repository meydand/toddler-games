// Enumerates every line the game speaks -> tools/phrases.json ({key: text}).
// Keep in sync with say()/buddy()/win() calls in index.html. Run: node tools/phrases.js
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const grab = (from, to) => { const a = html.indexOf(from), b = html.indexOf(to, a); if (a < 0 || b < 0) throw new Error('missing ' + from); return html.slice(a, b); };
const src = grab('const NUMS', '// ================= STATE') + grab('function clipKey', '\nlet clipSet') + grab('const NUMS_F', '\nfunction openAlbum');
const { NUMS, NUMS_M, OBJS, FOODS, qty, LETTERS, STICKERS, PRAISE, WORLDS, clipKey, albumLine, ANIMALS, HABS, aZeh, aSound, aExtra, aWhere, aLives, aWhatEat, aEats, aHide, aFound, aSnap } =
  new Function(src + ';return {NUMS,NUMS_M,OBJS,FOODS,qty,LETTERS,STICKERS,PRAISE,WORLDS,clipKey,albumLine,ANIMALS,HABS,aZeh,aSound,aExtra,aWhere,aLives,aWhatEat,aEats,aHide,aFound,aSnap};')();

const out = new Set();
const add = t => out.add(t);

add('שָׁלוֹם! אֲנִי יַנְשׁוּפִי. מָה נְשַׂחֵק הַיּוֹם?');
Object.values(WORLDS).forEach(w => add(w.say));

// win(line) plays [line, praise] as two clips
PRAISE.forEach(add);
add('מָצָאת אֶת כָּל הַזּוּגוֹת!'); add('צ׳וּ צ׳וּ!');

STICKERS.forEach(([, n]) => { add(n); add(`קִבַּלְתְּ מַדְבֵּקָה! ${n}!`); });
for (let k = 0; k <= STICKERS.length; k++) add(albumLine(k));

for (let n = 1; n <= 10; n++) {
  const N = NUMS[n];
  add(N); add(NUMS_M[n]); add(`זֶה הַמִּסְפָּר ${N}`); add(`זֶה הַמִּסְפָּר ${N}. נַסִּי שׁוּב`);
  add(`פּוֹצְצִי אֶת הַבָּלוֹן עִם הַמִּסְפָּר ${N}`);
  OBJS.forEach(o => { add(`זֶה הַמִּסְפָּר ${N}. בּוֹאִי נִסְפֹּר ${o.pl}!`); add(`יֵשׁ ${qty(n, o)}!`); });
  FOODS.forEach(f => { add(`הַמִּפְלֶצֶת רְעֵבָה! תְּנִי לָהּ ${qty(n, f)}`); add(`יַאמִּי! אָכַלְתִּי ${qty(n, f)}!`); });
}
add('נַסִּי שׁוּב. גַּעִי בַּצִּיּוּרִים וְנִסְפֹּר');
OBJS.forEach(o => add(`כַּמָּה ${o.pl} יֵשׁ? בּוֹאִי נִסְפֹּר`));

for (let k = 3; k <= 5; k++) for (let s = 1; s + k - 1 <= 10; s++) {
  const seq = Array.from({ length: k }, (_, i) => s + i);
  add(seq.map(x => NUMS[x]).join(', '));
  seq.forEach(m => add(`אֵיזֶה מִסְפָּר חָסֵר בָּרַכֶּבֶת? ${seq.map(x => x === m ? 'הממ' : NUMS[x]).join(', ')}`));
}

add('מִצְאִי זוּגוֹת. אוֹת, וּתְמוּנָה שֶׁמַּתְחִילָה בָּהּ');
LETTERS.forEach(L => {
  add(L.n); add(L.w);
  add(`${L.n}, ${L.s}`); add(`זוֹ ${L.n}`); add(`זוֹ ${L.n}. נַסִּי שׁוּב`);
  for (const [verb, what] of [['פּוֹצְצִי אֶת', 'הַבָּלוֹן'], ['תִּפְסִי אֶת', 'הַדָּג']])
    add(`${verb} ${what} עִם הָאוֹת ${L.n}. ${L.s}, כְּמוֹ ${L.w}`);
  add(`${L.n}. ${L.s}... ${L.s}... ${L.w}`);
  add(`${L.w}. הַמִּלָּה ${L.w} מַתְחִילָה בְּ${L.n}`);
  add(`זוֹ הָאוֹת ${L.n}. ${L.s}... ${L.s}... כְּמוֹ ${L.w}`);
  add(`${L.n}, כְּמוֹ ${L.w}`); add(`${L.n}, כְּמוֹ ${L.w}!`);
  add(`הַמִּלָּה ${L.w} מַתְחִילָה בְּ${L.n}`);
  add(`${L.w}. בְּאֵיזוֹ אוֹת מַתְחִילָה הַמִּלָּה ${L.w}? ${L.s}... ${L.w}`);
});

// animals world
add('נַסִּי שׁוּב'); add('קְלִיק!');
Object.values(HABS).forEach(H => add(H.n));
ANIMALS.forEach(a => {
  add(a.n); add(aZeh(a)); add(aExtra(a)); add(aHide(a)); add(aFound(a)); add(aSnap(a));
  if (a.s) { add(aSound(a)); add(`מִי אוֹמֵר ${a.s}?`); }
  if (a.h) { add(aWhere(a)); add(aLives(a)); }
  if (a.fo) { add(aWhatEat(a)); add(aEats(a)); add(a.fo[1]); }
});

const map = {};
for (const t of out) { const k = clipKey(t); if (map[k] && map[k] !== t) throw new Error('hash collision ' + k); map[k] = t; }
fs.writeFileSync(path.join(__dirname, 'phrases.json'), JSON.stringify(map, null, 1));
console.log(Object.keys(map).length, 'phrases');
