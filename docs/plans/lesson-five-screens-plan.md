# Plan: lesson ko 5 screens mein baantna

**Version:** 3 · **Date:** 2026-12-30 · **Status:** spec taiyaar, saare faisle tay (section 12). Phase 1 ban gaya (2026-12-30), live nahi hua.

**Badlaav ka itihaas:** version 2 mein bahari review ke paanch sawaal asli code aur local database par check hue
(section 2). Version 3 mein doosre review ke sudhaar jude: sections ki mapping, marking ka record, interview ka score aur
daily limit, warm-up ka kaam.

**Maqsad:** learner ek lesson poora kare to use saaf pata ho ki usne kya padha, kitna samjha aur kitna score mila.
Lesson aur quiz ab alag-alag page nahi, ek hi jagah honge.

## 1. Paanch screens

```
 1 Start  ──  2 Warm-up  ──  3 Learn  ──  4 Quiz  ──  5 Interview
                             ├ Samjho
                             ├ Example
                             └ Yaad rakho
```

| Screen | Learner kya dekhega | Lucy ka kaam | Content |
|---|---|---|---|
| **1. Start** | Kya seekhoge, kitna time lagega, ant mein kya aana chahiye | Lesson ka maqsad batana | Maujooda title, topic (108 lessons mein sirf ek hi objective likha hai), padhne ka time |
| **2. Warm-up** | "Tumhe iske baare mein kya pata hai?" 2 halke sawaal, koi number nahi katega | Pehle se kya pata hai, woh samajhna | **Naya** (section 6) |
| **3. Learn** | Ek baar mein ek hissa, ek hi Next button. Pehle adhoore hisse se shuru (index page 2026-12-30 ko hataya: learner ko kya kholna hai yeh sochna pad raha tha). Yaad rakho ke ant mein, page ke andar hi, 2 chhote sawaal (Quick check) | Mushkil hissa samjhana ("Ask Lucy") | Maujooda 4 sections |
| **4. Quiz** | Baaki sawaal → score → galat wale revise → dobara koshish | Galti kyun hui, yeh samjhana | Maujooda quiz |
| **5. Interview** | 4 sawaal, phir poora result | Jawaab par feedback, kamzor hissa, agla kadam | Maujooda interview ka chhota roop |

**Screen 3: 4 sections kis tab mein jaayenge.** Yeh mapping har lesson mein ek jaisi hai:

| Tab | Database ka section | Kitna | Tab ke ant mein |
|---|---|---|---|
| **Samjho** | `main_explanation` | ~430 shabd | Example par jao |
| **Example** | `practical_explanation` | ~330 | Yaad rakho par jao |
| **Yaad rakho** | `key_principles`, phir uske neeche `summary` | ~340 | Quick check ke 2 sawaal, phir Quiz par jao |

- Tabs sirf dikhane ka tareeka hain. Chaaron sections database mein alag rahenge, unka text nahi badlega.
- Koi section khaali ya gayab ho to uski jagah chhod di jaayegi. Koi naya, anjaan section aaye to woh Yaad rakho ke ant
  mein dikhega. Kuch bhi chupke se gayab nahi hoga.
- Quiz ke saare sawaal screen 3 ya 4 mein aate hain. Coding challenges `/practice` mein rehte hain (section 8).

**Screens ek-doosre par depend nahi karengi:**

1. **Koi lock nahi.** Learner kisi bhi screen par seedha ja sakta hai. Hum sirf agla kadam suggest karenge.
2. **Har screen apna data khud laayegi aur save karegi.** AI band ho to sirf screen 5 rukegi.
3. **Adhoora chalega.** Jo nahi kiya, wahan "abhi nahi kiya" aayega, zero nahi.
4. **Har screen ka apna link:** `/learn/lessons/<id>?step=quiz`. Refresh ya Back par wahi screen khulegi.
5. **Har screen alag component.** Aaj lesson page ki ek file 1,214 lines ki hai.

Judi hui cheez sirf ek hai: **result**. Woh sabka data padhta hai, par kisi screen ko rokta nahi.

**Bina login:** screen 1, 2, 3 khuli. Warm-up ka jawaab sirf browser mein. Screen 4 aur 5 ke liye login.

## 2. Paanch gates: code mein kya mila

| Gate | Nateeja | Kya karna hai |
|---|---|---|
| **1. Sections kitne hain?** | ✅ **4, paanch nahi.** Sabhi 155 published lessons mein theek 4. ADR 0013 ne ise pakka contract banaya hai. "Concept, Demo, Exercise, Challenge, Review" format repo mein kahin nahi mila | Kuch nahi. 4 sections → 3 tabs |
| **2. Quiz ka hisaab ek hai?** | ⚠️ **Aadha.** Lesson ke andar wale aur quiz ke sawaal ek hi table mein, ek hi tareeke se save hote hain. Par 3 kamiyaan hain (neeche) | Phase 1 |
| **3. Chhota interview bade se alag?** | ❌ **Nahi.** 4 jagah takraav (section 7) | Phase 4 |
| **4. Completion ke rules bachenge?** | ⚠️ **Haan, par** quiz links kai jagah alag likhe hain, aur 2 chhoti kamiyaan hain (neeche) | Phase 1 |
| **5. Purane learners safe?** | ✅ **Haan**, sirf cheezein jodne se. Par kai purane complete lessons ka quiz score hai hi nahi (section 3) | "Score nahi hai" dikhana |

**Gate 2 aur 4 ki kamiyaan, jo aaj ke code mein hain:**

1. **Sahi/galat browser batata hai, server nahi.** Server `is_correct` ko bina check kiye save kar leta hai. Jis number par
   lesson score banega, use server ko khud mark karna chahiye. Skill check mein yeh pehle se server par hota hai.
2. **Pehli koshish kahin dikhti nahi.** Har koshish alag row mein save hoti hai, isliye pehli kabhi mit-ti nahi. Par
   server screen ko sirf aakhri koshish bhejta hai.
3. **Skill check ka jawaab bhi quiz complete karne mein gina jaata hai**, jabki learner ne lesson padha hi nahi.
   ADR 0032 (D3) ka usool iske ulat hai.
4. **Lesson "khola" record na ho to quiz poora karke bhi lesson "unread" rehta hai.** Seedhe quiz link se yeh khatra badhta hai.
   **Yeh phase 1 mein hi theek hoga**, phase 2 ki table ka intezaar nahi. "Khola" ka record maujooda `lesson_progress`
   table mein rehta hai: quiz ka jawaab save karte waqt server woh row khud bana dega. Phase 2 ki `lesson_step_progress`
   sirf yeh yaad rakhti hai ki kaun si screen kholi. Lesson complete hona uspar kabhi depend nahi karega.

## 3. Score kaise banega

Teen score hamesha alag dikhenge:

```
 Python: List Comprehension
 Pehle kya pata tha      1 / 2        (score mein nahi)
 Quiz, pehli baar        6 / 10       60
 Quiz, revise ke baad    9 / 10       (score mein nahi)
 Interview                            72
 ─────────────────────────────────────────
 Lesson score                         66     "Close, thoda aur"
 Kamzor topic: nested loops   → Dobara padho
```

**Lesson score = quiz ki pehli koshish 50% + interview 50%.** (Tay, 2026-12-30)

| Sthiti | Kya hoga |
|---|---|
| Sirf quiz ya sirf interview hua | Uska apna score dikhega. Lesson score ki jagah "Interview baaki hai" |
| Learn screen ke 2 sawaal | Quiz mein gine jaayenge. Wahan jawaab diya to screen 4 mein dobara nahi aayenge |
| Kuch quiz sawaal chhode | "7 / 10 jawaab diye" dikhega, quiz score **tab tak nahi banega**. Neeche ka number hamesha kul sawaal hoga, chhode hue chupke se gayab nahi honge |
| Dobara koshish | Sirf "revise ke baad" badlega. Pehli koshish kabhi nahi |
| Skill check mein wahi sawaal pehle aa chuka | Pehli koshish nahi maani jaayegi. Quiz mein dobara poochha jaayega |
| Sawaal baad mein badal diya gaya | Purana sahi/galat waisa hi rahega jaisa us din tha. Aaj ke jawaab se dobara mark **nahi** karenge |
| Complete lesson mein naya sawaal juda | Lesson complete rahega. Score ke neeche "1 naya sawaal" |
| Interview mein sawaal skip kiya | 0. Maujooda interview ka yahi rule hai |
| Interview dobara diya | Sabse naya poora interview gina jaayega, kyunki har baar sawaal naye hote hain. Adhoora nahi gina jaayega |
| Purana complete lesson, par quiz ka record nahi | "Complete. Quiz score nahi hai". Zero nahi |

Aakhri row asli hai: local database ke 425 complete lessons mein se 328 mein ek bhi quiz jawaab save nahi hai.
Production ka yeh number alag ho sakta hai, phase 1 se pehle dekhna hoga.

"Sawaal badal gaya" wali row bhi asli hai: local mein 96 jawaab aise hain jo us waqt sahi the, par aaj ke sawaal se
milaane par galat lagte.

### Marking ka pakka rule

- **Quiz server mark karega**, us sawaal ke usi version se jo learner ko dikha tha. Har jawaab ke saath sawaal ka version
  pehle se save hota hai (`exercise_revisions`), isliye baad mein bhi dekha ja sakta hai ki kis cheez par mark hua.
- **Ek baar mark hua to dobara mark nahi hoga**, chahe sawaal badal jaaye.
- **Purane jawaab waise hi maane jaayenge.** Woh browser ne mark kiye the, par local ke sabhi 1,620 quiz jawaab apne samay
  ke sawaal se milaane par sahi nikle. Production par yahi check phase 1 se pehle chalana hai.
- **Interview** ka sawaal, answer key, jawaab aur number pehle se saath save hote hain. Ek cheez nahi hoti: kis prompt aur
  AI model ne mark kiya. Phase 4 mein har marked jawaab ke saath yeh bhi save hoga.

### Interview ka score 100 par kaise aata hai

Weight maujooda interview wale hi: fill in the blank 2, samjhao 4, coding 6, follow-up 2.
**Score = (weight × number) ka jod ÷ poochhe gaye sawaalon ke weight ka jod.** Jo sawaal poochha hi nahi gaya, uska
weight neeche nahi judta.

| Lesson | Poochhe gaye weight | Example |
|---|---|---|
| Coding wala | 2 + 4 + 4 + 6 = 16 | 100, 75, 50, 80 → (200 + 300 + 200 + 480) ÷ 16 = **74** |
| Bina coding, chhote case ke saath | 2 + 4 + 4 + 4 = 14 | 100, 75, 50, 80 → (200 + 300 + 200 + 320) ÷ 14 = **73** |

"Poochha nahi gaya" aur "skip kiya" alag hain: skip ka number 0 hai aur uska weight judta hai.

### Label aur complete hona

- Label maujooda interview wale hi: 80+ ready, 60+ close, 40+ practice, usse kam revise.
- **Lesson complete** aaj ki tarah quiz se hoga. Interview zaroori nahi.

## 4. Andar ka dhaancha

```
 5 screens  →  Progress  (kaun si screen kholi / poori ki)
            →  Quiz attempts, Interview sessions, Warm-up answers   (har ek alag)
                        ↓ sirf padhna
               Lesson result  (3 score + kamzor sawaal)
                        ↓
 Journey Authority  → agla kadam        Lucy → usi ko shabdon mein kehna
```

- **Lesson result** ek chhoti backend service hogi (`lesson_result_service`). Screens khud score nahi jodengi.
- Woh **sirf jod kar batayegi, faisla nahi karegi.** Review ne isi mein "mastery aur recommendations" bhi rakhe the. Hum
  nahi rakhenge: agla kadam Journey Authority tay karti hai, mastery Mentor OS. Doosra faisla lene wala banana ADR 0033 mana karta hai.
- **Lucy** kamzori AI se andaaza lagakar nahi batayegi. Galat hue sawaalon se woh seedha nikalegi (ADR 0026). AI sirf
  likhe hue jawaab aur code mark karega, jaise aaj interview mein karta hai.
- Interview ka score abhi **skill mastery nahi badlega.** 4 sawaal uske liye kam hain. Baad mein alag faisla.

**Kya yeh "reusable engine" hai?** Kaam ke hisaab se haan: ek hi 5-screen page sabhi lessons aur technologies par chalega,
kyunki har lesson ka dhaancha pehle se ek jaisa hai. Alag framework, settings ya plugin system abhi nahi banayenge. Pehli
aisi lesson jise sach mein alag screens chahiye, tab.

## 5. Database

Sab kuch **sirf jodna** hai. Purana data na hatega, na badlega.

| Data | Kahan | Naya? |
|---|---|---|
| Screen kholi / poori ki | `lesson_step_progress`: user, lesson, step, opened_at, finished_at. Ek screen ki ek row | Nayi table, phase 2 |
| Warm-up jawaab | `lesson_warmup_answers`: user, lesson, sawaal jaisa dikha tha, jawaab, sahi/galat, samay | Nayi table, phase 3 |
| Warm-up sawaal | `content_items.warmup`, khaali ho sakta hai | Naya column, phase 3 |
| Quiz koshish | `exercise_attempts`, jaisa hai. Har koshish nayi row | Nahi |
| Interview | `interview_sessions.lesson_id`, khaali = bada interview | Naya column, phase 4 |
| Teeno score | Kahin save nahi. Upar ke data se har baar banenge | Nahi |

Version 1 mein warm-up ke jawaab progress table ke ek khule JSON mein the. Review sahi tha, ab alag table hai.

**Warm-up sawaal `exercises` table mein nahi jaayenge.** Wahan ka har MCQ quiz complete hone, skill score aur bade
interview mein gina jaata hai.

## 6. Warm-up

**Kaam sirf samajhna hai, jaanchna nahi:**

- Learner ko pehle se kya pata hai, aur kya galat pata hai.
- Lucy ko yeh context dena.
- Ant mein dikhana ki pehle aur ab mein kitna fark aaya.

**Yeh kabhi nahi badlega:** quiz complete hona, quiz score, lesson score, skill mastery, XP ya streak. Learner ko bhi screen
par saaf likha milega: "Iska number nahi judega".

Yeh onboarding wale **skill check se alag** hai. Skill check ke jawaab mastery mein gine jaate hain (ADR 0032), warm-up ke
nahi. Isliye code mein iska naam `warmup` hi rahega, `diagnostic` nahi.

**Content:**

155 lessons ke liye 2-2 sawaal AI se banenge, phir review, phir publish. Naye lesson mein apne aap banenge. Jab tak
sawaal nahi hain, screen 2 par "Kitna jaante ho? Bilkul nahi / Thoda / Achhe se" aur ek khaali box dikhega. Isliye phase
1 is content ke liye nahi rukega.

## 7. Interview (screen 5)

**Sawaal:** 1 fill in the blank, 2 apne shabdon mein, 1 karke dikhane wala. Achhe par adhoore jawaab par ek follow-up.

| Kya jaanchna hai | Kis sawaal se |
|---|---|
| Concept samjha? | Fill in the blank |
| Apne shabdon mein bata sakta hai? | "Samjhao" sawaal |
| Asli kaam mein laga sakta hai? | "Is situation mein kya karoge?" sawaal |
| Problem solve kar sakta hai? | Coding, **ya** coding ka matlab na ho to ek chhota case |

- **Coding har lesson mein zaroori nahi.** Aaj yeh technology se tay hota hai (Python ho to coding hamesha). Ab lesson se
  tay hoga. Jo sawaal nahi hai, score uske bina theek banega.
- Sawaal lesson ke **topic/objective** aur text, dono se banenge. Aaj sirf title aur text se bante hain.
- **"Pehle lesson khatam karo" wali shart** lesson interview par nahi lagegi.

**Bade interview se alag rakhna.** Aaj ke code mein yeh 4 takraav hain:

1. Naya interview shuru karte hi learner ka har adhoora interview band ho jaata hai.
2. Interview page ki list mein lesson wale bhi mil jaayenge.
3. Interview page pehla adhoora interview utha leta hai, chahe woh lesson wala ho.
4. Sawaal repeat na hon, iske liye sirf aakhri 10 interviews dekhe jaate hain. Chhote interviews unhe bhar denge.

**Rule:** ek bada interview aur har lesson ka ek interview saath-saath adhoora reh sakta hai. Usi lesson ka dobara kholne
par wahi chalega, naya nahi banega.

**Daily limit: har learner ko din mein 5 lesson interview.** Ek interview mein lagbhag 4-7 AI calls lagti hain, aur aaj
interview par mujhe koi limit nahi mili.

| Baat | Rule |
|---|---|
| Kahan lagegi | Server par, database mein. AI ko bulane se **pehle** jagah book hogi |
| Do tabs ek saath | Ginna aur book karna ek hi lock ke andar, isliye limit paar nahi hogi. Usi lesson ke do interview bhi nahi banenge |
| Refresh ya adhoora dobara kholna | Nahi gina jaayega, wahi interview chalega |
| Beech mein chhod diya | Gina jaayega, AI ka kharcha ho chuka |
| AI sawaal nahi bana paaya | Server 2 baar koshish karega. Phir bhi fail ho to booking hat jaayegi, **nahi gina jaayega**. Server beech mein band hua to booking 5 minute mein khud hat jaayegi |
| AI jawaab mark nahi kar paaya | Jawaab screen par rahega, learner dobara bhejega. Naya interview nahi gina jaayega |
| Din kab badalta hai | UTC ke hisaab se, yaani India mein subah 5:30. Lucy ki daily limit bhi aise hi chalti hai. Learner ko uske apne samay mein dikhega ki kab khulega |
| Bada interview | Is 5 mein nahi gina jaayega |

## 8. Practice module

Alag hi rahega. `/practice/<lesson>` ka **quiz** screen 4 mein aayega aur purane quiz links wahan bhej diye jaayenge.
**Coding challenges** wahin rahenge, screen 5 ke neeche ek link: "Aur coding practice". Screen 5 ka coding sawaal interview
ke saath banta hai, isliye practice kharab ho to bhi chalega. Practice theek karna alag kaam hai.

## 9. Banane ka order

Har phase akela live ja sakta hai. Order review wala hai: warm-up ab interview se pehle.

| Phase | Kya | Database | Size |
|---|---|---|---|
| **1** | 5 screens, tabs, links, quiz screen 4 mein. Server khud mark kare, pehli koshish ka score, seedhe quiz link se bhi lesson complete, section 2 ki chaaron kamiyaan. Screen 2 simple roop mein, screen 5 par quiz ka result | Nahi | Bada |
| **2** | Account mein progress save, "wahin se shuru karo". Kaun kis screen tak pahuncha, yeh data yahin se jama hoga | `lesson_step_progress` | Chhota |
| **3** | Warm-up: generation, review, 155 lessons, jawaab save | `content_items.warmup`, `lesson_warmup_answers` | Medium |
| **4** | Lesson interview, bade se alag, poora lesson score | `interview_sessions.lesson_id` | Medium |
| **5** | Lucy ka lesson ke ant wala feedback. Admin report: log kis screen par ruk rahe hain | Nahi | Medium |

Phase 1 ke baad kuch learners ko dikha kar hi aage badhna behtar hai.

## 10. Kya toot sakta hai

| Khatra | Bachaav |
|---|---|
| Google search se lesson gayab hona | Screen 1 aur 3 ka poora text HTML mein rahega, bas chhupa hua |
| "Next step" button galat jagah bhejna | Dashboard ka link `dashboardPrimaryHref` se banta hai. Goal page, journey path, lesson page aur "Lucy se wapas" ke quiz links alag likhe hain, sab badalne honge. Coding challenge ke links waise hi rahenge |
| Phone ke offline jawaab | Purane app ke jawaab mein bhi sahi/galat aata hai. Server use lega par bharosa nahi karega |
| Doosri bhasha mein quiz | Server option ke number se mark karega, uske text se nahi |
| Interview ke baad bhi "Continue practice" dikhna | Aaj interview practice nahi gina jaata. Phase 4 mein ginna hoga, iske liye ek decision record |
| Lucy ki line "I never track it" | **Aaj bhi poori sach nahi hai:** app lesson page par bitaya time save karta hai. Padhna complete maanne mein woh istemal nahi hota, par line phase 1 mein badalni chahiye |
| Mobile par 5 naam na samaana | Mobile par "3/5 Learn" aur progress bar |

**Tests jo badlenge:** `journey-authority`, `journey-freshness`, `quiz-stepper`, `lucy-lesson`, `learn-seo`,
`learn-mobile-width`.

**Shuru karne se pehle:**

1. `lesson-view.tsx`, `interview_service.py` aur inke aas-paas ka kaam abhi commit nahi hua hai. Pehle use commit karna hoga.
2. Production par do ginti, sirf padhne wali: kitne complete lessons ka quiz record nahi hai, aur kitne purane jawaab apne
   samay ke sawaal se nahi milte.

## 11. Kab maanein ki kaam ho gaya

- Naya learner bina madad ke paanchon screens poori karke apna score dekh leta hai.
- Har screen seedhe link se, akele khulti hai, aur seedha quiz karne par bhi lesson complete hota hai.
- Browser galat `is_correct` bheje to bhi server sahi mark karta hai.
- Chaaron sections har published lesson mein dikhte hain (sabhi 155 par check).
- Quiz ke beech sawaal badal diya jaaye to bhi marking dikhe hue sawaal se hoti hai.
- Bina coding wale lesson mein bhi interview 100 tak ja sakta hai.
- Do tabs se ek saath 6th interview shuru nahi hota, aur AI fail hone par ginti nahi badhti.
- Warm-up ke jawaab se quiz, score, mastery, XP aur streak mein kuch nahi badalta.
- 10 mein 6 sahi, phir dobara mein 9: pehla score 60 hi rehta hai.
- Skill check ke jawaab se koi lesson complete nahi hota.
- Bada interview adhoora chhod kar lesson interview diya: dono bache rehte hain.
- AI band karke test: screen 1-4 poori chalti hain.
- Purane complete lessons complete hi dikhte hain, bina score wale zero nahi dikhate.
- Mobile (375px) aur desktop par koi sideways scroll nahi.

## 12. Aapke faisle

| # | Sawaal | Faisla (sab tay, 2026-12-30) |
|---|---|---|
| 1 | Lesson score ka formula? | Quiz pehli koshish 50% + interview 50% |
| 2 | Kya yeh har lesson aur har technology ka standard hoga? | Haan. Lesson ka dhaancha pehle se ek hai |
| 3 | Interview zaroori ya optional? | Optional. Quiz se lesson complete |
| 4 | Interview dobara dene par kaun sa score gine? | Sabse naya poora wala |
| 5 | Din mein kitne lesson interview? | 5 |
| 6 | "Poora lesson ek saath dekho" ka option? | Haan, revision ke liye |
| 7 | Screens ke naam? | English mein Start, Warm-up, Learn, Quiz, Interview. Baaki site ki bhasha ke hisaab se |
