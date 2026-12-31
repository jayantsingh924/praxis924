# "Explain this differently": plan v2.1

**Status:** v2.1, 2026-12-30. Code ban gaya. Sirf **"Simpler words"**, sirf `gpt-4o` se, jaanch mein **pass** hua. Comparison
aur example fail hue, isliye band hain aur unke button nahi hain. Poora feature default mein band hai
(`EXPLAIN_DIFFERENTLY_ENABLED=false`); production mein kholne ke liye `ALLOW_PAID_PROVIDERS=true` bhi chahiye.
Neeche ka plan teenon tareekon ka hai; button ab seedha "Explain in simpler words" hai.

| Prompt aur model | Jawaab padhe | Technically galat (kam se kam) | Kya galat tha |
|---|---|---|---|
| 1.0, gpt-4o-mini | 30 | 3 | foundation model "basic"; token register se; class method ko `cls` nahi |
| 1.1, gpt-4o-mini (poora section bhi bheja, kaste niyam) | wahi 30 hisse | 2 | order dene ko "transform" kaha; `while` ki ulti tulna |
| 1.2, gpt-4o-mini (code sirf "example" mein) | naye 30 | 4 | GET ko stop sign kaha; set mein galat rang; crash hone wala code; pdb ka banaya hua niyam |
| 1.2, gpt-4o-mini, sirf "simpler" | 10 aur | 1 | `alembic history` ko sirf "ho chuki" migrations bataya |
| 1.2, gpt-4o | wahi 30 hisse | 2 | GET/POST/PUT ko dine-in/takeout/delivery kaha; bina `key` React "puri list re-render" karta hai |
| **1.2, gpt-4o, sirf "simpler"** | **30 naye, 30 lessons** | **0** | Pass. 27/30 asli text se aasaan (seema 27): do lesson hi dohrate hain, ek ne sirf setup samjhaya |

Ek jawaab ne kaha ki mypy mein error na aaye to code "type-safe" hai. Yeh badha-chadhakar kaha hai, par lesson ke apne
shabd hain. **Jawaab lesson jitna hi sahi hoga:** lesson galat ho to yeh bhi galat hoga.

Prompt 1.2 par tareeke ke hisaab se galat: `gpt-4o` par simpler 0/10, analogy 1/10, example 1/10; `gpt-4o-mini` par
simpler 1/20, analogy 1/10, example 3/10 (analogy wala: `@app.get()` ko stop sign kehna). Yeh ginti aakhri 30 se pehle ki hai.

Doosri AI call se jaanch bhi aazmayi: pdb wali galti nahi pakdi aur kai sahi jawaab rok diye, isliye nahi jodi.
`gpt-4o` na chale to koi doosra model jawaab nahi likhta (`REVIEWED_MODELS`); learner ko "Try again" dikhta hai.
Prompt ya model badle to 30 jawaabon ki jaanch dobara.
**Kahan:** lesson ki screen 3 (Learn), sirf Understand aur Example mein.

**Maqsad:** learner kisi hisse par atke to lesson chhode bina, usi jagah, wahi baat doosre tareeke se samajh le.
Feature chhota, tez, sahi aur sasta rahe.

## 1. Learner kya dekhega

1. Har chhote heading ke hisse ke ant mein ek chhoti line: **"Need another explanation?"**. Teenon vikalp hamesha khule
   nahi dikhte.
2. Dabane par: **Simpler words**, **Real-life comparison**, **Another example**.
3. Jawaab usi hisse ke neeche ek box mein. Upar ke vikalp se tareeka badla ja sakta hai, box wahi rehta hai. Ek hisse
   par ek hi jawaab khula hota hai, taaki page lamba na ho.
4. Box ke neeche: "AI-generated. It may contain mistakes.", **Hide**, **Report**, **Ask Lucy**.

- Asli lesson ka text kabhi nahi badalta.
- Phone par box ki unchai seemit hai aur andar scroll hota hai. Hide dabane par learner usi paragraph par wapas.
- Remember mein button nahi. Quiz mein bhi nahi, warna jawaab pata chal jaayega.
- Guest ko line dikhegi, dabane par sign up ka link.
- Lucy khud nahi bolti ([Lucy Screen Rules](../product/lucy-screen-rules.md)).

## 2. Abhi kya hai (code dekhkar)

| Cheez | Haal |
|---|---|
| "Explain code" button | Hai, par us par **koi daily limit nahi** |
| Lucy ki limit | 50 roz, 10 har minute. Pehle dekhti hai, jawaab ke **baad** ginti hai, isliye ek saath bheje sawaal limit paar kar sakte hain |
| Ask Lucy | Lesson ke sirf **pehle 3,000 characters** padhti hai. Akela Main Explanation ausatan 3,043 ka hai, isliye Example aksar Lucy tak pahunchta hi nahi |
| AI ka text dikhana | HTML nahi chalta, yeh pehle se surakshit hai. Par diagram (mermaid) wala code block SVG banata hai |
| AI provider | Ek band ho to doosra apne aap. Hum yahi raasta lenge, koi model pakka nahi likhenge |
| Lesson | 155 published. Understand mein aam taur par 6 heading, Example mein 5 |

## 3. Hissa pehchanna: sirf server karega

Pehle plan tha ki server aur browser dono heading todein. **Badla:** sirf server todega, isliye dono ke alag hone ka sawaal
hi nahi.

- Lesson ke jawaab mein har section ke saath `explain_blocks: [{id, end_line}]` aayega. Browser bas us line par button
  lagata hai.
- `id` = us hisse ke heading aur text ka hash. Heading aage-peeche ho to bhi jawaab galat paragraph par nahi jud sakta.
  Text badla to `id` badal gaya, aur purana jawaab apne aap chhoot gaya.
- Learner ke paas purana page khula ho aur `id` ab na mile: "This lesson was updated. Refresh to continue."

Todne ki jaanch: aam heading, code block ke andar `#`, heading ke andar heading, ek naam ke do heading, Hindi, khaas
characters.

## 4. Server

`POST /content/items/{lesson_id}/explain` mein `block_id`, `style` (`simpler`, `analogy`, `example`), `language`.
Browser text **nahi** bhejta, isliye is raaste se koi AI se apna kuch aur nahi likhwa sakta.

Explanation ka kaam apni alag service mein hoga, Lucy ki chat se alag. AI, prompt aur limit ka dhaancha wahi purana.

**Cache key:** `explain:{prompt_version}:{block_id}:{style}:{language}`, 30 din.
Lesson ka version alag se nahi chahiye, `block_id` khud text ka hash hai. Model ka naam key mein **nahi**: provider beech
mein badal sakta hai, aur tab wahi jawaab baar-baar banta. Model, prompt version aur samay jawaab ke saath save honge,
taaki admin dekh sake.

**Ek sawaal ka raasta:**

1. Login, subscription, lesson published, hissa maujood.
2. Saved jawaab hai? Turant do. Limit nahi kat-ti.
3. Is key par **taala** lo. Taala kisi aur ke paas hai to turant "ban raha hai" (202) aur browser thodi der mein dobara
   poochta hai. Server par koi request ruk kar intezaar nahi karti, warna 100 learners baaki site ko bhi rok dete. In
   logon ki limit nahi kat-ti.
4. Limit mein se **pehle hi 1 jagah book** karo. Jagah nahi to taala kholo aur 429, AI ko bulaye bina.
5. AI ko bulao, jawaab jaancho (khaali nahi, seema se lamba nahi, beech mein kata nahi).
6. **Taala ab bhi mera hai?** Tabhi save karo, booking pakki karo, taala kholo. Yeh jaanch aur save ek hi atomic kadam hai.
7. AI fail ho to booking wapas, kuch save nahi.

**Taala:** har taale mein us request ka apna token hota hai.
- 30 second ka hota hai, aur jab tak AI chal raha hai server use har 10 second mein badhata hai. AI ka ek provider atke
  to system agle par jaata hai, isliye fixed 60 second kam pad sakte the.
- Server band ho jaaye to badhana ruk jaata hai aur 30 second mein taala khud khul jaata hai.
- Zyada se zyada 10 minute, taaki atki hui request hamesha taala na pakde rahe.
- Token mel na khaye to jawaab **save nahi hota**. Yaani purani request naye jawaab ko kabhi nahi mita sakti.

**Limit:** Lucy chat, Explain code aur yeh, teenon ek hi jagah se guzrenge.

| Baat | Rule |
|---|---|
| Roz ki 50 | (pakki ginti + chalu bookings) 50 se kam ho tabhi nayi booking. Ginna aur book karna ek hi atomic kadam |
| Har minute 10 | Teenon ki milakar, wahi 50 wale kadam mein hi jaanchi jaayegi. Saved jawaab aur "ban raha hai" wali poochtaach nahi ginte |
| Booking ki umar | 10 minute. Server crash ho to booking khud hat jaati hai, learner ki roz ki limit nahi khaati |
| Booking wapas | AI fail ho, kuch na aaye, ya admin ne beech mein jawaab hata diya |

Explain code abhi ki tarah stream hoga. Lucy chat ka baaki vyavhaar nahi badlega.

**Jawaab dheere-dheere likhkar nahi aayega, poora ek saath aayega.** Review mein streaming tha. Wajah:
- Jawaab 120 shabd ka hai, aur dikhane se **pehle** jaancha ja sakta hai.
- Aadha jawaab kabhi save nahi ho sakta.
- Learner browser band kar de to bhi jawaab poora banega aur agle ke liye save hoga. Uski 1 ginti kategi.

## 5. Prompt ke niyam

- Sirf diya gaya hissa samjhao. Lesson ke khilaaf kuch nahi, naya mushkil topic nahi.
- API ka vyavhaar, code ka output ya koi tathya **mat gadho**. Hisse mein jaankari kam ho to yahi bolo.
- Technical shabd wahi rakho jo lesson mein hain, Hindi mein bhi.
- **Real-life comparison:** misaal ke baad ek line mein asli technical matlab bhi. Misaal asli baat ki jagah nahi leti.
- **Another example:** code tabhi jab hisse mein code ho.
- 120 shabdon tak. HTML, link, tasveer aur diagram nahi. Screen bhi inhe nahi dikhayegi.

## 6. Galat jawaab hatana

- **Learner:** Report dabaye to maujooda "report issue" mein jaata hai, hissa aur tareeka saath likha hota hai.
- **Admin:** lesson par wahi box khole to usme 2 aur button: **Remove** aur **Write again**, aur model, prompt version,
  samay. Sirf wahi ek jawaab hat-ta hai, baaki nahi.
- "Write again" AI ka apna purana cache bhi chhodta hai, warna wahi galat jawaab laut aata.
- **Usi waqt purana jawaab ban raha ho to:** Remove aur Write again jawaab ke saath uska **taala bhi hata dete hain**.
  Purani request ka token ab mel nahi khaata, isliye uska jawaab save nahi hoga. Us learner ka browser naya jawaab maangega.
- Alag admin page nahi, database mein badlaav nahi.

## 7. Ask Lucy ko pata hoga learner kahan tha

Link mein sirf `block_id`, `style` aur `language` jaayenge, text nahi. Server unse khud nikaalega: lesson, tab, heading,
us hisse ka text, aur jo jawaab learner ne abhi padha.

Lucy ke 3,000 characters is kram mein bharenge. Jagah kam pade to **neeche wala** kat-ta hai:

| Kram | Kya | Sabse zyada |
|---|---|---|
| 1 | Lesson ka naam, tab aur chuna hua heading | 200 |
| 2 | Us hisse ka asli text | 1,800 |
| 3 | Learner ne jo AI jawaab padha, "AI ka likha" likhkar | 1,000 |
| 4 | Baaki lesson | Jo jagah bache |

1,985 hisson mein se sirf 19 hi 1,800 se lambe hain (aam hissa 349 ka). Unka shuru ka text jaayega.

Saved jawaab khatam ho chuka ho to baaki sab phir bhi milega. Naya chat system nahi.

Bina hissa chune Ask Lucy kholne par 3,000 wali kami bani rahegi. Woh alag kaam hai, is plan mein nahi.

## 8. Jab kuch kharab ho

| Kya hua | Learner ko kya dikhega |
|---|---|
| AI band | "Couldn't explain this right now" aur Try again. Ginti nahi kat-ti |
| Limit khatam | "Daily Lucy limit reached" aur kab khulegi. Saved jawaab phir bhi khulte hain |
| Redis band | Explain differently aur Explain code: **AI nahi chalega**, 503 aur Try again. Lesson padhna chalta rahega |
| Jawaab mein bahut der | 45 second baad "Taking longer than usual" aur Try again. Peeche bana jawaab phir bhi save hota hai |
| Server beech mein band | Taala 30 second mein, booking 10 minute mein khud hat jaati hai |

**Lucy chat Redis band hone par bhi chalti rahegi,** jaise aaj. Yeh pehle ka soch-samajhkar liya faisla hai (Redis ki
chhoti gadbad se Lucy band na ho). Ise badalna ho to alag faisla.

Button dabane se score, mastery, XP, streak ya "Completed" par koi asar nahi.

## 9. Tay baatein

| Baat | Faisla |
|---|---|
| Limit | Lucy ki 50 mein hi |
| Jawaab | Sabko ek, 30 din |
| Button | Har heading par, Understand aur Example |
| Galat jawaab | Admin ek-ek hata sake |
| Ask Lucy | Hissa pata hoga |
| Redis band | Naya AI jawaab nahi; sirf Lucy chat chalti rahegi |
| Database | Koi badlaav nahi |
| Learner ke hisaab se alag jawaab | Baad mein |

## 10. Banane ka order

| Kadam | Kya | Priority |
|---|---|---|
| 1 | Server par hissa todna, `explain_blocks` | P0 |
| 2 | API, prompt, saved jawaab, taala, booking wali limit (chat aur Explain code par bhi) | P0 |
| 3 | Admin ka Remove aur Write again | P0 |
| 4 | Screen: button, box, tareeka badalna, phone | P1 |
| 5 | Ask Lucy ko hissa batana | P1 |
| 6 | 10 lessons ke 30 jawaabon ki jaanch. **Iske bina live nahi** | P0 |
| 7 | Docs aur CHANGELOG. `make verify` jab aap bolo | P2 |

**Kadam 6 kaise:** har tareeke ke 10 jawaab, kuch Hindi. Har jawaab chaar baaton par: technically sahi, usi hisse par,
bhasha saaf, asli text se aasaan. **Technically galat ek bhi nahi chalega**, prompt theek karke phir se. Baaki teen mein
30 mein se 27 pass.

**Kadam 2 aur 3 ki jaanch mein yeh zaroor ho:** ek saath kai request par AI ek hi baar chale; 1 ginti bachi ho to teen
request mein se ek hi chale; crash ke baad booking hate; Remove ke baad purana jawaab wapas na aaye; Redis band par 503.

**Naya dhaancha nahi banega.** Maujooda AI service, Redis aur Lucy ki limit hi use hongi.

**Kaamyaabi:** atka hua learner khud aage badh paaye. AI kitni baar chala, yeh kaamyaabi nahi hai.
