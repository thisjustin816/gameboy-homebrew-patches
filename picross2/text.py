"""Every text the patch changes, as (Zed's wording, new wording).

The build stops if the ROM's text is not the first one. "\\n" starts a new line.
Each game message is a separate string at the address given, and some continue
the line the message before them left open, so a few start with "\\n" or end
with a space.
"""

# Address in bank 2: (old, new).
MESSAGES = {
    # How to Play
    0x6E1D: ("Top numbers,", "Top numbers and"),
    0x6F95: ("For example 5", "For example, 5"),
    0x6FAF: ("\nshows to chisel\n5 boxes vertically.", "\nmeans to chisel\n5 boxes vertically."),
    0x704D: ("this one is 3 and 1", "This one is 3 and 1,"),
    0x706D: ("\nso you must chisel\n3 boxes in a row\nthen 1 box. ",
             "\nso you must chisel\n3 boxes in a row,\na gap, then 1 box. "),
    0x70CB: ("If you don't\nsolve the puzzle\nin time,it's", "If you don't\nsolve the puzzle\nin time, it's"),
    0x720D: ("To get hints\nselect Yes at the\n(With Hint?) box.",
             "To get a hint,\nselect YES in the\n\"With Hint?\" box."),
    0x729D: ("\nFirst the top", "\nFirst the top,"),
    # The rules of Wario's Picross
    0x767C: ("First,you won't\nbe told\nif you make\na mistake.", "First, you won't\nbe told\nif you make\na mistake."),
    0x7792: ("If you enjoy\nplaying\ncarefully", "If you'd rather\nsolve at\nyour own pace,"),
    0x77CE: ("select Time Limit\nOFF in the\nconfig screen.", "turn TIME LIMIT\nOFF on the\nCONFIG screen."),
    # Stage clear and what comes next
    0x7836: ("Oh no!   ", "But wait! "),
    0x7882: ("Only one more! ", "One for an ace! "),
    0x7A64: ("Think \nfast and...", "It's a little\ndifferent!"),
    0x7AFC: ("From stage 4\nand on you will\nhave 90 minutes  ", "From stage 4 on,\nyou have\n90 minutes "),
    0x7B48: ("in total for\neach puzzle.", "for all 4 pieces.\nUse them well!"),
    0x7BBC: ("Stages 7 anis\non are harder.", "Stages 7 and\non are harder."),
    0x7BEA: ("There's no\ncelebrating\nuntil all 4 pieces", "Solving one of\nthe 4 pieces gets\nno fanfare."),
    0x7C2E: ("are solved.  \nGood luck!", "Fewer clues, but\ngood luck!"),
    0x7E3A: ("Good job! \nEasy Picross\nis all cleat.", "Good job! \nEasy Picross\nis all clear."),
}

# The last message: where its text starts, two bytes before its pointer in the translation.
NEXT_STAGE = (0x7E7E, "Go to the \nnext stage.")

# (mode, stage, number): (old, new). Easy Picross has one stage.
CAPTIONS = {
    ("easy", 1, 1): ("chisel", "pick"),
    ("mario", 1, 6): ("swarm", "Help me!"),
    ("mario", 2, 1): ("television", "living room"),
    ("mario", 2, 7): ("heater", "kotatsu"),
    ("mario", 3, 4): ("Tom Thumb", "Issun-boshi"),
    ("mario", 3, 5): ("Golden Boy", "Kintaro"),
    ("mario", 3, 9): ("Peach Boy", "Momotaro"),
    ("mario", 5, 3): ("hike", "field trip"),
    ("mario", 5, 4): ("lunch", "lunch duty"),
    ("mario", 5, 8): ("athletics", "sports day"),
    ("mario", 5, 10): ("arrival", "first day"),
    ("mario", 6, 2): ("entrance", "dice game"),
    ("mario", 6, 10): ("Game Boy", "Right now!"),
    ("mario", 7, 6): ("friends", "dance time"),
    ("mario", 7, 7): ("piggyback", "shoulder ride"),
    ("mario", 8, 4): ("daycare", "nursery aide"),
    ("mario", 8, 5): ("police", "policewoman"),
    ("mario", 9, 6): ("karate", "kung fu"),
    ("mario", 9, 10): ("musclemen", "Look at us!"),
    ("wario", 1, 4): ("Peeping Tom", "Stop staring!"),
    ("wario", 1, 6): ("black cat", "jinx"),
    ("wario", 1, 9): ("scary dog", "hates dogs"),
    ("wario", 1, 10): ("salesman", "Buy something!"),
    ("wario", 3, 7): ("date", "matchmaking"),
    ("wario", 4, 1): ("sunrise", "New Year's dawn"),
    ("wario", 4, 4): ("sailing", "summer sea"),
    ("wario", 4, 10): ("goodbye", "farewell"),
    ("wario", 6, 1): ("Pick me!", "You're all so tall!"),
    ("wario", 6, 5): ("Mario's Picross?", "Picross, Mario?"),
    ("wario", 6, 7): ("I did it!", "Oh, is it done?"),
    ("wario", 6, 9): ("Missed!", "Not going well..."),
    ("wario", 9, 2): ("whale", "sperm whale"),
    ("wario", 9, 5): ("igloo", "snow hut"),
    ("wario", 10, 2): ("Plesiosaur", "Plesiosaurus"),
    ("wario", 10, 4): ("fossil", "Black Beauty"),
    ("wario", 10, 5): ("Pteranadon", "Pteranodon"),
}

# (volume, number): (old, new). Every letter is a puzzle, so a phrase is only letters, spaces and one line
# break. The game keeps the number of letters of each phrase in a table, so the count has to stay the same.
PHRASES = {
    (2, 4): ("A Lynx To\nThe Past", "Win some\nLose sum"),
    (2, 5): ("The Legend\nof Zed", "The Wizard\nof Ahs"),
    (2, 6): ("Thresher\n Island", "Oh my gourd\nMerci"),
    (3, 5): ("Alibaba in\nWonderland", "Newton saw\nthe ape fall"),
    (3, 7): ("A will is a\ndead giveaway", "Is Mister Turtle\nat home"),
}
