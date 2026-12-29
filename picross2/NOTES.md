# Picross 2 notes

The patch carries only the bytes it changes. The translation comes separately,
from [Zed's page](https://www.romhacking.net/translations/2303/). Zed's terms
allow sharing it only as the IPS in its unchanged zip, never as a patched ROM.

The Japanese game is the source for every new line, and Zed's text for where a
line sits and how it is stored. No native speaker has reviewed the wording.

## Messages

Addresses are in bank 2. The last column names what backs up the new wording. A
row without an entry is a reading of the Japanese shown beside it.

- "Nintendo's Mario's Picross" is the How to Play text of the official English
  release of the first game, which explains the same rules: "3 consecutive boxes
  and 1 single box, separated by at least 1 space".
- "Players' descriptions" are the pages for this game on
  [Super Mario Wiki](https://www.mariowiki.com/Picross_2),
  [Picross Wiki](https://picross.miraheze.org/wiki/Picross_2) and
  [Nintendo Life](https://www.nintendolife.com/reviews/2009/08/picross_2_retro).
  They give 90 minutes for all four pieces from stage 4, and no notice of a
  finished piece from stage 7.
- "Dictionary" is the sense of じっくり, "taking your time".

Neumaennl's [guide to the game's text](https://gamefaqs.gamespot.com/gameboy/577353-picross-2/faqs/78173)
broadly agrees with the messages. It does not cover the Quick Picross phrases.

| Address | Japanese | Before | After | Basis |
|---|---|---|---|---|
| `0x6e1d` | うえにある すうじ と | Top numbers, | Top numbers and | Grammar |
| `0x6e51` | ヒント にして フィールドにあるマスを けずっていきます。 | hint at a secret picture. | are clues for which boxes to chisel. |  |
| `0x6eb3` | フィールドのなかに かくされた え がかんせいします。 (アルファベットの"N") | and the picture is shown. (the letter N) | and the hidden picture appears. (the letter N) |  |
| `0x6f95` | たとえば この『5』は | For example 5 | For example, 5 | Punctuation |
| `0x6faf` | たてに れんぞくして 5マス けずることを しめしています。 | shows to chisel 5 boxes vertically. | means chisel 5 in a column with no gaps. | Wording |
| `0x704d` | たとえば この『3』と『1』は | this one is 3 and 1 | This one is 3 and 1, | Punctuation |
| `0x706d` | ひだりから3マスけずり さらに はなれた ところを1マスけずる ことを しめしています。 | so you must chisel 3 boxes in a row then 1 box. | so you must chisel 3 in a row, skip at least 1, then chisel 1. | Nintendo's Mario's Picross |
| `0x70cb` | もんだいには せいげんじかん が あります。それまでに え をかんせいできないと | If you don't solve the puzzle in time,it's | If you don't solve the puzzle in time, it's | Punctuation |
| `0x7175` | ですから あわてないで しんちょうに・・・。 | But try not to panic! | So don't panic. Be careful... |  |
| `0x71a5` | けずってはいけないマスが わかったら『×』のしるしを つけておくと てがかり が ふえて べんりです。 | You can mark boxes you think are clear with an "×". | Put an "×" on any box you shouldn't chisel. They make good clues. |  |
| `0x720d` | 『ヒントをつかう?』で はい を せんたくすると ヒントの ルーレットが まわります。 | To get hints select Yes at the (With Hint?) box. | To get a hint, select YES in the "With Hint?" box. | Nintendo's Mario's Picross |
| `0x729d` | さいしょは うえのカーソル | First the top | First the top, | Punctuation |
| `0x72d9` | すると とまったところの たてと よこのマスの こたえ が すべて わかります。 | The answers for that combination will be shown. | Every answer in that row and column will be shown. |  |
| `0x732b` | それでは がんばってください。 | So good luck! | Now, good luck! |  |
| `0x7646` | ワリオのピクロスでは ちょっとルールが ちがいます。 | Wario's Picross has different rules. | Wario's rules are a bit different. |  |
| `0x767c` | まず、まちがったところを けずっても そのまちがいを おしえてくれません。 | First,you won't be told if you make a mistake. | First, you won't be told if you make a mistake. | Punctuation |
| `0x76c8` | ですから ミスをしても じかんが へることは ありません。 | Mistakes won't reduce remaining time. | So mistakes won't reduce your time. |  |
| `0x7704` | でも きっとむずかしいと おもいます。 | It can be a challenge. | But I'm sure it will be hard. |  |
| `0x772c` | もんだいを とくための てがかりは すべて じぶんで みつけて ください。 | Use all the clues to solve the puzzle. | You'll have to find all the clues on your own. |  |
| `0x7778` | あ、 それから・・・・・ | Oh, also... | Oh, one more thing... |  |
| `0x7792` | せいげんじかんなしで じっくりパズルを たのしみたいひとは | If you enjoy playing carefully | If you'd rather solve at your own pace, | Dictionary |
| `0x77ce` | 『せってい』で せいげんじかん "なし" をせんたくしてください。 | select Time Limit OFF in the config screen. | turn TIME LIMIT OFF on the CONFIG screen. | The menu's own labels |
| `0x7818` | それでは がんばってね! | So good luck!!! | Now, good luck!!! |  |
| `0x7836` | このステージには | Oh no! | This stage has... |  |
| `0x784a` | もう1つ もんだいがあります! | One more puzzle! | one more puzzle! |  |
| `0x7882` | デキルあなたにもう1もん! | Only one more! | One more for a pro! |  |
| `0x78d8` | このステージは みごとクリアされました。 つぎのステージへ すすんでね。 | This stage is clear. Go to the next stage. | Nicely done! You cleared this stage! Go to the next stage. |  |
| `0x7922` | このステージのもんだいは すべてクリアされました。 つぎのステージへ すすんでね。 | This stage is clear. Go to the next stage. | You cleared every puzzle! Go to the next stage. |  |
| `0x7976` | おっと それから・・・・ | Also... | Whoops, one more thing... |  |
| `0x79c8` | ちょっとイジワルですが ちょうせんしてみてください。 | It can be hard but please try. | It's a bit nasty, but give it a try. |  |
| `0x7a00` | このステージは みごとクリアされました。 | This stage is all clear. | Nicely done! You cleared this stage! |  |
| `0x7a2a` | さて、つぎは はらはらどきどきの クイックピクロスです。 | It's time for Quick Picross. | Next up, the nail-biting Quick Picross. |  |
| `0x7a64` | これまでとは ちょっとちがいますよ! | Think fast and... | A bit different: solve Japanese letters to spell English phrases! | Rewritten for this patch |
| `0x7a9a` | このステージのもんだいは すべてクリアされました。 | This stage is all clear. | You cleared every puzzle! |  |
| `0x7ace` | みごとクイックピクロスは クリアされました。 | Quick Picross is cleared. | Nicely done! You cleared Quick Picross! |  |
| `0x7afc` | ステージ4からは せいげんじかんが ぜんぶあわせて 90ぷん になります。 | From stage 4 and on you will have 90 minutes | From stage 4 on, you have 90 minutes | Players' descriptions |
| `0x7b48` | じょうずに じかんを つかって クリアしてね。 | in total for each puzzle. | for all 4 pieces. Use them well! | Players' descriptions |
| `0x7b78` | さて、つぎは、ふたたび いらいらどきどきの クイックピクロスです。 | Here's more exciting Quick Picross action. | Next up, more maddening, nail-biting Quick Picross. |  |
| `0x7bbc` | ステージ7からは さらにむずかしくなります。 | Stages 7 anis on are harder. | From stage 7 on, it gets even harder. | Typo, and the Japanese |
| `0x7bea` | もんだいの4ぶんの1が かんせいしても ファンファーレはなりません | There's no celebrating until all 4 pieces | Solving one of the 4 pieces gets no fanfare. | Players' descriptions |
| `0x7c2e` | てがかりが ちょっとへるけど がんばってね! | are solved. Good luck! | You'll have a bit less to go on, but good luck! |  |
| `0x7c5c` | さて、つぎは、ふたたび いらいらウキウキの クイックピクロスです。 | Here's more exciting Quick Picross action. | Next up, more maddening but fun Quick Picross. |  |
| `0x7cd4` | でも、 まだおわらないよ! | It's not over yet! | But it's not over yet! |  |
| `0x7cf0` | いよいよ さいごの もんだいです。 | One final puzzle. | Finally, the last puzzle. |  |
| `0x7d14` | さいごのもんだいは とってもおおきくて とってもハードです! | This last puzzle is very big! | The last puzzle is really big and really hard! |  |
| `0x7d52` | マリオのピクロスは すべてクリアされました! パーフェクトです!!! | Mario's Picross is all clear! Perfect!!! | You cleared all of Mario's Picross! Perfect!!! |  |
| `0x7d98` | マリオのピクロスは すべてクリアされました! | Mario's Picross is all clear! | You cleared all of Mario's Picross! |  |
| `0x7dc6` | ワリオのピクロスは すべてクリアされました! パーフェクトです!!! | Wario's Picross is all clear! Perfect!!! | You cleared all of Wario's Picross! Perfect!!! |  |
| `0x7e0c` | ワリオのピクロスは すべてクリアされました! | Wario's Picross is all clear! | You cleared all of Wario's Picross! |  |
| `0x7e3a` | おめでとうございます。 やさしいピクロスは すべてクリアされました。 | Good job! Easy Picross is all cleat. | Good job! You cleared all of Easy Picross! | Typo, and as above |
| `0x7e7e` | つぎのステージへ すすんでね。 | o to the next stage. | Go to the next stage. | Pointer |

- `0x7a64` says that Quick Picross differs a little from the puzzles before it.
  The new line adds how it works in this patch.
- "Nicely done!" stands for みごと, which the game uses when a stage ends after
  nine puzzles. "You cleared every puzzle!" is for すべて, used after all ten.
- The ending repeats いよいよ, "at last", for the last stage and the last puzzle.
  Both start with "Finally" here.

## Captions

"Dictionary" means [Jisho](https://jisho.org) or another reference gives that
meaning. "Seihen" is the Japanese speaker who helped Zed in the
[2014 forum thread](https://www.romhacking.net/forum/index.php?topic=18753.0).
"The guide" is Neumaennl's. A row without an entry is a reading of the Japanese
and the picture that nothing else confirms.

| Stage | Japanese | Before | After | Basis |
|---|---|---|---|---|
| Easy 03 | コーヒーカップ | coffee | coffee cup |  |
| Easy 04 | かいちゅうどけい | watch | pocket watch | Dictionary |
| Easy 06 | カンテラ | lamp | lantern |  |
| Easy 09 | むしめがね | magnifier | magnifying glass |  |
| Easy 10 | ぬいぐるみ | teddy bear | stuffed animal |  |
| Mario 1-01 | ことり | bird | little bird |  |
| Mario 1-03 | つきとふくろう | owl | moon and owl |  |
| Mario 1-06 | たすけてくれぇ | swarm | Help me! |  |
| Mario 2-01 | リビングルーム | television | living room |  |
| Mario 2-05 | トイレでしんぶん | toilet | bathroom reader |  |
| Mario 2-06 | おふろ | bathing | bath time |  |
| Mario 2-07 | こたつ | heater | kotatsu |  |
| Mario 2-08 | せんぷうき | fan | electric fan |  |
| Mario 2-09 | ドライヤー | dryer | hair dryer |  |
| Mario 3-02 | にんぎょひめ | mermaid | Little Mermaid |  |
| Mario 3-04 | いっすんぼうし | Tom Thumb | Issun-boshi | Name |
| Mario 3-05 | きんたろう | Golden Boy | Kintaro | Name |
| Mario 3-09 | ももたろう | Peach Boy | Momotaro | Name |
| Mario 3-10 | ジャックとまめのき | Jack | Jack's beanstalk |  |
| Mario 4-02 | プロレス | wrestling | pro wrestling |  |
| Mario 5-03 | えんそく | hike | field trip | Dictionary |
| Mario 5-04 | きゅうしょくとうばん | lunch | cafeteria duty | Dictionary |
| Mario 5-06 | ほけんしつ | infirmary | nurse's office |  |
| Mario 5-07 | さんかんび | open day | open house |  |
| Mario 5-08 | うんどうかい | athletics | field day | Dictionary |
| Mario 5-09 | しんたいそくてい | measurement | height check |  |
| Mario 5-10 | にゅうがく | arrival | first day | Dictionary |
| Mario 6-01 | バンジージャンプ | bungee | bungee jump |  |
| Mario 6-02 | はいります | entrance | Place your bets! | Picture |
| Mario 6-04 | えいがかん | movie | movie theater |  |
| Mario 6-05 | おはなみ | flower viewing | cherry blossoms |  |
| Mario 6-08 | クレーンゲーム | crane game | claw machine |  |
| Mario 6-10 | いま していること | Game Boy | You, right now! |  |
| Mario 7-01 | テレビゲームだいすき | video game | video game fan |  |
| Mario 7-02 | おもちゃのとりあい | my toy! | toy fight |  |
| Mario 7-03 | むしとり | bug hunt | bug catcher |  |
| Mario 7-05 | おねしょ | bedwetter | wet the bed |  |
| Mario 7-06 | おゆうぎ | friends | dance recital | Dictionary |
| Mario 7-07 | かたぐるま | piggyback | shoulder ride | Dictionary |
| Mario 7-08 | こわいイヌがねてる | sleeping dog | scary dog asleep |  |
| Mario 7-09 | しちごさん | shrine visit | Shichi-Go-San | Dictionary |
| Mario 7-10 | おしおき | punishment | spanking |  |
| Mario 8-01 | にほんぶよう | dancer | Japanese dancer |  |
| Mario 8-02 | バスガイド | tour guide | bus tour guide |  |
| Mario 8-04 | ほぼさん | daycare | daycare teacher | Dictionary |
| Mario 8-05 | ふけいさん | police | policewoman | Dictionary |
| Mario 8-06 | アイドル | idol | pop idol |  |
| Mario 8-07 | バニーガール | bunny girl | Playboy bunny |  |
| Mario 8-10 | レースクイーン | race queen | grid girl |  |
| Mario 9-04 | うんそうやさん | delivery man | mover |  |
| Mario 9-06 | けんぽうか | karate | kung fu fighter | Dictionary |
| Mario 9-10 | おれたちをみてくれ | musclemen | Look at us! |  |
| Mario 10-04 | ペガサス | pegasus | Pegasus | Proper name |
| Mario 10-07 | ケルベロス | cerberus | Cerberus | Proper name |
| Mario 10-10 | おうごんのマスク | golden mask | King Tut's mask |  |
| Wario 1-02 | ペンキぬり | painting | house painting |  |
| Wario 1-03 | ちこく、ちこく! | I'm late! | I'm late, I'm late! |  |
| Wario 1-04 | なにみてんのよ! | Peeping Tom | Quit staring! | Seihen |
| Wario 1-06 | ジンクス | black cat | jinx | Dictionary |
| Wario 1-08 | イヌのさんぽ | dog walker | walking the dog |  |
| Wario 1-09 | いぬぎらい | scary dog | scared of dogs |  |
| Wario 1-10 | かうまでうごかねぇぜ | salesman | pushy salesman | Seihen |
| Wario 2-02 | おちゃでもどう? | ask out | Grab a drink? |  |
| Wario 2-03 | ワゴンセール | sales cart | bargain bin |  |
| Wario 2-04 | コンビニまえヤンキー | loitering | delinquents |  |
| Wario 2-06 | たちよみ | browsing | just browsing |  |
| Wario 2-09 | ショーウィンドウ | window display | window shopping |  |
| Wario 3-02 | かんぱい | toast | Cheers! |  |
| Wario 3-06 | ふたりのり | double ride | riding double |  |
| Wario 3-07 | おみあい | date | matchmaking | Dictionary |
| Wario 3-09 | あつあつカップル | hot couple | lovebirds |  |
| Wario 4-01 | はつひので | sunrise | New Year's dawn | Dictionary |
| Wario 4-04 | なつのひのうみ | sailing | summer sea |  |
| Wario 4-05 | きりのロンドン | London | London fog |  |
| Wario 4-06 | みずうみのふうけい | lakeshore | lakeside view |  |
| Wario 4-07 | アルペンホルン | Alphorn | alphorn | Common noun |
| Wario 4-08 | かさをさすおんな | umbrella woman | under a parasol |  |
| Wario 4-10 | わかれのきてき | goodbye | farewell | Dictionary |
| Wario 5-01 | なん | Solving | With tough | Seihen and the guide |
| Wario 5-02 | もん | challenging | puzzles | Seihen and the guide |
| Wario 5-03 | こく | puzzles | conquered | Seihen and the guide |
| Wario 5-04 | ふく | within | and beaten | Seihen and the guide |
| Wario 5-05 | じ | the time | in the time | Seihen and the guide |
| Wario 5-06 | かん | limit | allowed | Seihen and the guide |
| Wario 5-07 | せい | helps to | by the | Seihen and the guide |
| Wario 5-08 | げん | promote | limit, | Seihen and the guide |
| Wario 5-09 | おわり | brain | we end | Seihen and the guide |
| Wario 5-10 | なやむ | growth. | the agony. | Seihen and the guide |
| Wario 6-01 | みんな、せがたかいなあ | Pick me! | You're all so tall! | Seihen |
| Wario 6-02 | よしスーパーキノコで | super mushroom | Super Mushroom! |  |
| Wario 6-03 | おおきくなって!! | Growing! | I get big, and... | Seihen |
| Wario 6-05 | マリオがピクロス? | Mario's Picross? | Picross, Mario? | Seihen |
| Wario 6-07 | おや、できたのかな? | I did it! | Oh, is he done? | Seihen |
| Wario 6-09 | うまくいかないね・・ | Missed! | Not so easy... | Seihen |
| Wario 6-10 | できた!あれみんなは? | Everyone left! | I did it! ...Guys? | Seihen |
| Wario 7-03 | おおぐま | bear | big bear |  |
| Wario 8-01 | うみへのだいいっぽ | hatchlings | off to the sea |  |
| Wario 8-03 | トローリング | fishing | big-game fishing |  |
| Wario 8-04 | スイカわり | melon smashing | melon splitting |  |
| Wario 8-05 | うみのおとこ | seaman | man of the sea |  |
| Wario 8-07 | こうらぼし | tanning | sunbathing |  |
| Wario 8-10 | シャコがいがあしを! | My leg's caught! | Clam got my leg! |  |
| Wario 9-02 | マッコウクジラ | whale | sperm whale |  |
| Wario 9-03 | はくちょうのむれ | swans | flock of swans |  |
| Wario 9-05 | かまくら | igloo | snow hut | Dictionary |
| Wario 9-06 | いぬぞり | dogsled | dog sledding |  |
| Wario 10-02 | プレシオサウルス | Plesiosaur | Plesiosaurus | Name |
| Wario 10-04 | ブラック・ビューティー | fossil | Black Beauty | Name of a fossil |
| Wario 10-05 | プテラノドン | Pteranadon | Pteranodon | Spelling |
| Wario 10-07 | パキケファロサウルス | Tylosteus | Pachycephalosaurus | Name |
| Wario 10-10 | じゃくにくきょうしょく | law of the jungle | eat or be eaten |  |

- Mario 6-02, はいります, means "coming in". The caption goes by the picture, a
  bare-chested man reaching over a mat like a dice dealer, on a stage with
  pachinko and a casino. No reference confirms that. Seihen read the words as
  guests being welcomed in, and the guide has "Enter the ring".
- Wario 5 shows ten kanji whose captions are their readings. Together they form
  a phrase about beating hard puzzles within a time limit, so the ten English
  captions form one sentence.
- Wario 6 holds two comic strips. "Mario Basketball" is 6-01, 02, 03, 04, and
  09, and "Mario's Picross" is 6-05, 06, 07, 08, and 10.
- Wario 10-07 was "Tylosteus", a name that was
  [formally rejected in 1986](https://en.wikipedia.org/wiki/Pachycephalosaurus).
  The right name is 105 pixels wide in the game's letters and the box holds 87,
  so the patch draws it in nine narrower glyphs.

## Quick Picross

Each Japanese phrase opens like a saying, a song, or a title and turns into
something else near the end. [Japanese Wikipedia](https://ja.wikipedia.org/wiki/ピクロス2)
calls that deliberate: GOT IT! asks for the next letter, and a wrong guess costs
time. The English lines do the same with sayings, songs, and titles that English
speakers know. All of them are older than the game, which came out on October
19, 1996.

"Thread" means the 2014 forum thread explains the joke. "Search" means a search
confirmed the original saying. A row without an entry is a well-known original
that was not looked up. "Guess" means the original is worked out from how the
line opens.

| Phrase | Japanese | Plays on | Meaning | Basis | English | The English plays on |
|---|---|---|---|---|---|---|
| 1-1 | しちにんのさむがりや | 七人の侍, the film Seven Samurai | Seven people who feel the cold | Thread | Seven Shiverers | Seven Samurai |
| 1-2 | うまのみみにねんど | 馬の耳に念仏, "prayers in a horse's ear" | Clay in a horse's ear | Thread | You Can Lead a Horse to Clay | You can lead a horse to water |
| 1-3 | ふしぎのくにのアリババ | ふしぎの国のアリス, Alice in Wonderland | Ali Baba in Wonderland | Thread | Through the Looking Glass with Ali Baba | Through the Looking-Glass |
| 1-4 | わがはいはねころんでいる | 吾輩は猫である, the novel I Am a Cat | I am lying down, with "neko" (cat) inside the verb | Thread | I Am Catnapping | I Am a Cat |
| 1-5 | ゆきがふったらゆきだおれ | 雪だるま, a snowman | When it snows, I collapse | **Guess** | When It Snows, It Floors Me | When it rains, it pours |
| 1-6 | コンドルはとんびじゃない | コンドルは飛んでいく, El Condor Pasa | The condor is not a kite | Thread | El Condor No Es Pasta | El Condor Pasa |
| 1-7 | しょうねんよたいしたもんだ | 少年よ大志を抱け, "Boys, be ambitious" | Boy, that's impressive | Thread | Boys, Be Ambidextrous | Boys, be ambitious |
| 1-8 | マリオとワリカン | Mario & Wario, the 1993 game | Mario and splitting the bill | Thread | Mario and Worry over the Bill | Mario & Wario |
| 1-9 | はなよりダンシングクイーン | 花より団子, "dumplings over flowers" | Dancing Queen over flowers | Thread | Fresh as a Dancing Queen | Fresh as a daisy, and the song Dancing Queen |
| 1-10 | ぼうずにくけりゃけさがため | 坊主憎けりゃ袈裟まで憎い, "hate the priest and you hate even his robe" | Hate the priest, and it's a scarf hold | Thread | One Bad Apple Spoils the Punch | One bad apple spoils the bunch |
| 2-1 | やねのうえのバイオモンスター | 屋根の上のバイオリン弾き, Fiddler on the Roof | A biomonster on the roof |  | Fiddler on the Rocks | Fiddler on the Roof |
| 2-2 | いぬもあるけばぼうけんきぶん | 犬も歩けば棒に当たる, "a dog that walks runs into a stick" | A dog out walking feels adventurous |  | Every Dog Has Its Day Trip | Every dog has its day |
| 2-3 | やみつきになるのがピクルスだ | ピクロス, Picross itself | It's pickles that get you hooked | **Guess** | You'll Get Hooked on Mario's Piecrust | Mario's Picross |
| 2-4 | かってかぶとのおすをもらった | 勝って兜の緒を締めよ, "after a win, tighten your helmet strap" | Won, and got a male beetle | Search | Don't Rest on Your Larvae | Don't rest on your laurels |
| 2-5 | ほたるのひかりまどうしのつえ | 蛍の光 窓の雪, the Auld Lang Syne tune | The light of fireflies, a wizard's staff |  | Old Acquaintance Be a Frog | Should old acquaintance be forgot |
| 2-6 | ひょうたんからコマンタレブー | 瓢箪から駒, "a horse out of a gourd" | Out of a gourd, comment allez-vous | Search | Out of the Bleu, Comment Allez-Vous | Out of the blue |
| 2-7 | キノコといえばスーパーマーケット | スーパーマリオ, Super Mario | Speaking of mushrooms, the supermarket | **Guess** | Say Mushrooms, Think Super Market Bros. | Super Mario Bros. |
| 2-8 | にかいからめぐちゃんがてをふる | 二階から目薬, "eye drops from upstairs" | Meg waves from upstairs |  | Like Herding Kates | Like herding cats |
| 2-9 | なつはサーフィンふゆはスキヤキ | スキー, skiing | Surfing in summer, sukiyaki in winter | **Guess** | Summer's for Surfing, Winter's for Skillets | Winter's for skiing |
| 2-10 | とんでひにいるなつのおじょうさん | 飛んで火に入る夏の虫, "summer bugs fly into the fire" | A summer girl flies into the fire |  | Like a Moth to a Flamenco Dancer | Like a moth to a flame |
| 3-1 | ゆきのふるよはたのしいペチャクチャ | ペチカ, a song about a stove on a snowy night | On a snowy night, a fun chatter |  | Chestnuts Roasting on an Open Mic | Chestnuts roasting on an open fire |
| 3-2 | マリオとルイージはいつもなかをたべたのか | いつも仲良し, "always good friends" | When did Mario and Luigi eat the monaka? | **Guess** | Mario and Luigi Always Get a Long Lunch | Always get along |
| 3-3 | やきゅうもすきだけどサッちゃんもすき | サッカー, soccer | I like baseball, but I like Sacchan too | **Guess** | I Like Baseball, but I Like Dennis Too | Tennis |
| 3-4 | かきくえばかねがなくてもなんとかなるさ | 柿くへば鐘が鳴るなり, a haiku by Shiki | Eat a persimmon and you'll get by without money |  | Ask Not for Whom the Bill Tolls | Ask not for whom the bell tolls |
| 3-5 | さるもきからおちるのをニュートンはみた | 猿も木から落ちる, "even monkeys fall from trees" | Newton saw the monkey fall from the tree | Search | To Err Is Human, to Fall, Newtonian | To err is human, to forgive, divine |
| 3-6 | ごいけんごかんそうはニンテンドウまで | None found | Send your thoughts to Nintendo |  | Questions, Comments? Write to Nintendo | A plain line, as in Japanese |
| 3-7 | もしもしかめやまさんはいらっしゃいますか | もしもしかめよ, a song about the tortoise and the hare | Hello, is Mr. Kameyama in? ("kame" is a tortoise) |  | Hello, Tortoise? Is Andy Hare There? | The tortoise and the hare |
| 3-8 | じんせいらくありゃくもにおどろくこともある | 人生楽ありゃ苦もあるさ, a TV theme song | Life has its joys, and spiders that scare you |  | Into Each Life Some Spiders Must Crawl | Into each life some rain must fall |
| 3-9 | うらのはたけでポチがなくなくはたらいている | 裏の畑でポチが鳴く, a children's song | Pochi works in tears in the back field |  | Just Whistle While You Weep | Whistle while you work |
| 3-10 | おじいさんはやまにしばたさんをさがしにいった | おじいさんは山へ柴刈りに, how the Peach Boy story opens | Grandpa went to the hills to look for Mr. Shibata |  | Jack Traded the Cow for Mr. Bean | Jack trades the cow for magic beans |

The puzzles are the 454 Japanese characters of the original. The translation had
replaced the pictures of the first 52 characters with the English alphabet, and
the patch puts them back. Solving a character fills in its share of the English
letters, one or more, and GOT IT! asks for those letters.

The shop curtain says WANKO in the original, for wanko soba, where a waiter
keeps refilling a small bowl. A stack of bowls grows beside Mario with each
solved character. The translation drew a plain awning there. The patch restores
the curtain, and the sign reads SOBA.

## How the text is stored

- Messages are 16-bit glyph codes, `$FFFE` for a new line and `$FFFF` for the
  end. The pointers are in code (`ld a,lo` / `ld [$D56D],a` / `ld a,hi` /
  `ld [$D56E],a`) and in tables at `0xb551` and `0x6c2ae`.
- The font is at `0x5c000`, with glyph positions at `0x3534` and widths at
  `0x3434`. Letters in messages are two pixels apart, and in captions and
  phrases one. Common pairs of letters have a glyph for each spacing: the ones
  for messages are `$AB` to `$DE`. The patch fills `$F1` to `$FF`, which were
  empty.
- Caption pointers are at `0x24e16` (Easy), `0x24469` (Mario) and `0x57480`
  (Wario). A caption is x, y, codes, `$FFFF` and `$00`. The patch centers it at
  x 45. The box holds 87 pixels, and the 88th draws over its frame.
- The 30 phrase pointers are at `0x20a5b`, and the number of puzzles in each
  phrase is at `0x2061c`. The pictures of the characters start at `0x1f400`,
  eight bytes each.
- The patch adds a table and code at the end of bank 8. The table has a pointer
  for each phrase to its characters and to how many letters each one reveals.
  The game reaches the code at `0x20764`, where it picks the next puzzle, and at
  `0x20927`, where it draws what was solved.
- The translation moved the text of the last stage-clear message to `$7E7E` and
  left its pointer at `$7E80`, one letter in.
- "relaxed" on the CONFIG screen is four tiles at `0x76830`. The shop sign is at
  `0x41150`, and the GOT IT! button at `0x413b0` and `0x414b0`.
