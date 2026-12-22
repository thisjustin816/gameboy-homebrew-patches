# Picross 2 notes

Zed's readme for the translation could not be found, so its terms are unknown.
The patch carries only the bytes it changes.

## Messages

Addresses are in bank 2. The last column says what the new wording rests on:

- "Nintendo's Mario's Picross" is the How to Play text of the official English
  release of the first game, which explains the same rules: "3 consecutive boxes
  and 1 single box, separated by at least 1 space".
- "Players' descriptions" are the pages for this game on
  [Super Mario Wiki](https://www.mariowiki.com/Picross_2),
  [Picross Wiki](https://picross.miraheze.org/wiki/Picross_2) and
  [Nintendo Life](https://www.nintendolife.com/reviews/2009/08/picross_2_retro).
  They give 90 minutes for all four pieces from stage 4, and no notice of a
  finished piece from stage 7.
- "Plain Japanese" is a translation nobody else has confirmed.
- "Free" keeps the point of the line and changes its words to fit the box.

| Address | Japanese | Before | After | Basis |
|---|---|---|---|---|
| `0x6e1d` | うえにあるすうじと | Top numbers, | Top numbers and | Grammar |
| `0x6f95` | たとえばこの『5』は | For example 5 | For example, 5 | Punctuation |
| `0x6faf` | たてにれんぞくして5マスけずることをしめしています。 | shows to chisel 5 boxes vertically. | means to chisel 5 boxes vertically. | Wording |
| `0x704d` | たとえばこの『3』と『1』は | this one is 3 and 1 | This one is 3 and 1, | Punctuation |
| `0x706d` | ひだりから3マスけずり さらにはなれたところを1マスけずることをしめしています。 | so you must chisel 3 boxes in a row then 1 box. | so you must chisel 3 boxes in a row, a gap, then 1 box. | Nintendo's Mario's Picross |
| `0x70cb` | それまでにえをかんせいできないと | If you don't solve the puzzle in time,it's | If you don't solve the puzzle in time, it's | Punctuation |
| `0x720d` | 『ヒントをつかう?』で はい をせんたくすると ヒントのルーレットがまわります。 | To get hints select Yes at the (With Hint?) box. | To get a hint, select YES in the "With Hint?" box. | Nintendo's Mario's Picross |
| `0x729d` | さいしょは うえのカーソル | First the top | First the top, | Punctuation |
| `0x767c` | まず、まちがったところをけずっても そのまちがいをおしえてくれません。 | First,you won't be told if you make a mistake. | First, you won't be told if you make a mistake. | Punctuation |
| `0x7792` | せいげんじかんなしで じっくりパズルを たのしみたいひとは | If you enjoy playing carefully | If you'd rather solve at your own pace, | Dictionary sense of じっくり |
| `0x77ce` | 『せってい』で せいげんじかん "なし" をせんたくしてください。 | select Time Limit OFF in the config screen. | turn TIME LIMIT OFF on the CONFIG screen. | The menu's own labels |
| `0x7836` | このステージには | Oh no! | But wait! | Free |
| `0x7882` | デキルあなたにもう1もん! | Only one more! | One for an ace! | Free |
| `0x7a64` | これまでとは ちょっとちがいますよ! | Think fast and... | It's a little different! | Plain Japanese |
| `0x7afc` | ステージ4からは せいげんじかんが ぜんぶあわせて90ぷんになります。 | From stage 4 and on you will have 90 minutes | From stage 4 on, you have 90 minutes | Players' descriptions |
| `0x7b48` | じょうずに じかんをつかって クリアしてね。 | in total for each puzzle. | for all 4 pieces. Use them well! | Players' descriptions |
| `0x7bbc` | ステージ7からは さらにむずかしくなります。 | Stages 7 anis on are harder. | Stages 7 and on are harder. | Typo |
| `0x7bea` | もんだいの4ぶんの1が かんせいしても ファンファーレはなりません | There's no celebrating until all 4 pieces | Solving one of the 4 pieces gets no fanfare. | Players' descriptions |
| `0x7c2e` | てがかりが ちょっとへるけど がんばってね! | are solved. Good luck! | Fewer clues, but good luck! | Plain Japanese |
| `0x7e3a` | やさしいピクロスは すべてクリアされました。 | Good job! Easy Picross is all cleat. | Good job! Easy Picross is all clear. | Typo |
| `0x7e7e` | つぎのステージへ すすんでね。 | o to the next stage. | Go to the next stage. | Pointer |

"The answers for that combination will be shown" stays as it was. The Japanese
says the column and row, but Nintendo's own text for the first game has the
same words as the translation.

## Captions

"Dictionary" means [Jisho](https://jisho.org) or another reference gives that
meaning. "Reading only" means the Japanese is plain but nothing else confirms
the wording.

| Stage | Japanese | Before | After | Basis |
|---|---|---|---|---|
| Easy 01 | ピック | chisel | pick | Dictionary |
| Mario 1-06 | たすけてくれぇ | swarm | Help me! | Reading only |
| Mario 2-01 | リビングルーム | television | living room | Reading only |
| Mario 2-07 | こたつ | heater | kotatsu | Reading only |
| Mario 3-04 | いっすんぼうし | Tom Thumb | Issun-boshi | Name |
| Mario 3-05 | きんたろう | Golden Boy | Kintaro | Name |
| Mario 3-09 | ももたろう | Peach Boy | Momotaro | Name |
| Mario 5-03 | えんそく | hike | field trip | Dictionary |
| Mario 5-04 | きゅうしょくとうばん | lunch | lunch duty | Dictionary |
| Mario 5-08 | うんどうかい | athletics | sports day | Dictionary |
| Mario 5-10 | にゅうがく | arrival | first day | Dictionary |
| Mario 6-02 | はいります | entrance | dice game | **Uncertain** |
| Mario 6-10 | いま していること | Game Boy | Right now! | Reading only |
| Mario 7-06 | おゆうぎ | friends | dance time | Dictionary |
| Mario 7-07 | かたぐるま | piggyback | shoulder ride | Dictionary |
| Mario 8-04 | ほぼさん | daycare | nursery aide | Dictionary |
| Mario 8-05 | ふけいさん | police | policewoman | Dictionary |
| Mario 9-06 | けんぽうか | karate | kung fu | Dictionary |
| Mario 9-10 | おれたちをみてくれ | musclemen | Look at us! | Reading only |
| Wario 1-04 | なにみてんのよ! | Peeping Tom | Stop staring! | Reading only |
| Wario 1-06 | ジンクス | black cat | jinx | Dictionary |
| Wario 1-09 | いぬぎらい | scary dog | hates dogs | Reading only |
| Wario 1-10 | かうまでうごかねぇぜ | salesman | Buy something! | Reading only |
| Wario 3-07 | おみあい | date | matchmaking | Dictionary |
| Wario 4-01 | はつひので | sunrise | New Year's dawn | Dictionary |
| Wario 4-04 | なつのひのうみ | sailing | summer sea | Reading only |
| Wario 4-10 | わかれのきてき | goodbye | farewell | Dictionary |
| Wario 6-01 | みんな、せがたかいなあ | Pick me! | You're all so tall! | Reading only |
| Wario 6-05 | マリオがピクロス? | Mario's Picross? | Picross, Mario? | Reading only |
| Wario 6-07 | おや、できたのかな? | I did it! | Oh, is it done? | Reading only |
| Wario 6-09 | うまくいかないね・・ | Missed! | Not going well... | Reading only |
| Wario 9-02 | マッコウクジラ | whale | sperm whale | Reading only |
| Wario 9-05 | かまくら | igloo | snow hut | Dictionary |
| Wario 10-02 | プレシオサウルス | Plesiosaur | Plesiosaurus | Name |
| Wario 10-04 | ブラック・ビューティー | fossil | Black Beauty | Name of a fossil |
| Wario 10-05 | プテラノドン | Pteranadon | Pteranodon | Spelling |

## Uncertain lines

- Mario 6-02, "dice game": はいります means "going in". The picture looks like a
  dice dealer reaching over a mat, and the words may be the dealer's call. No
  reference confirmed that. "Entrance" does not fit the picture.
- "But wait!" and "One for an ace!" are free. The first replaces このステージには
  ("this stage has"), which runs into the next line, "One more puzzle!".
- Mario 5-03, 5-08, 6-10 and 7-07 and Wario 6-05 and 10-02 were defensible
  before. The new captions are closer to the Japanese.

## Quick Picross phrases

Each letter is a puzzle, and the game keeps each phrase's number of letters in a
table at `0x2061c`, so a new phrase must have the same number.

| Phrase | Japanese | Starts as |
|---|---|---|
| 2-4 | かってかぶとのおすをもらった | 勝って兜の緒を締めよ, a proverb about staying on guard after a win |
| 2-5 | ほたるのひかりまどうしのつえ | 蛍の光 窓の雪, a song |
| 2-6 | ひょうたんからコマンタレブー | 瓢箪から駒, a proverb about something unexpected coming true |
| 3-5 | さるもきからおちるのを ニュートンはみた | 猿も木から落ちる, "even monkeys fall from trees" |
| 3-7 | もしもしかめやまさんは いらっしゃいますか | もしもしかめよ, a song about a turtle |

## How the text is stored

- Messages are 16-bit glyph codes, `$FFFE` for a new line and `$FFFF` for the
  end. The pointers are in code (`ld a,lo` / `ld [$D56D],a` / `ld a,hi` /
  `ld [$D56E],a`) and in tables at `0xb551` and `0x6c2ae`.
- The font is at `0x5c000`, with glyph positions at `0x3534` and widths at
  `0x3434`. Letters in messages are two pixels apart, and in captions and
  phrases one. Common pairs of letters have a glyph for each spacing: the ones
  for messages are `$AB` to `$DE`.
- Caption pointers are at `0x24e16` (Easy), `0x24469` (Mario) and `0x57480`
  (Wario). A caption is x, y, codes, `$FFFF` and `$00`. The patch centers it at
  x 45.
- The 30 phrase pointers are at `0x20a5b`.
- The translation moved the text of the last stage-clear message to `$7E7E` and
  left its pointer at `$7E80`, one letter in.
- "relaxed" on the CONFIG screen is four tiles at `0x76830`.
