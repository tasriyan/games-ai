"""
Who there is, and what is out of place in the keeper's room on each night.

Nine people come to supper, and every one of them is a light that belongs in the sky. Four things can be known about a guest: the
hour they came, the colour of their coat, what they take in their tea and where they sat. Any two of the four give exactly one of
the nine, and any two of the nine have exactly one of the four in common.

A night is written down as evidence. Each piece speaks about one of the four things: it says either what is so ("is") or what
can't be so ("not"). "where" names the things in the room that show it, each with the sentence that is said when it is shown to
the keeper. "short" is the same for the list at the end of the night. What the visitor reads when looking at a thing says what is
there and leaves the conclusion to the visitor. Nothing in here ever goes to the page before it is known there: see visit.py.
"""

SIGNS = {
    "hour": {"ask": "When did your guest come?", "values": {"four": "at four", "five": "at five", "six": "at six"}},
    "coat": {"ask": "What colour is their coat?", "values": {"blue": "blue", "yellow": "yellow", "red": "red"}},
    "tea": {"ask": "What do they take in their tea?", "values": {"milk": "milk", "lemon": "lemon", "honey": "honey"}},
    "seat": {"ask": "Where did they sit?", "values": {"fire": "by the fire", "window": "by the window", "ladder": "on the ladder"}},
}

GUESTS = {
    "vesper": {"name": "Vesper", "light": "the evening star", "note": "Always the first one out in the evening.", "hour": "four", "coat": "blue", "tea": "milk", "seat": "fire"},
    "mona": {"name": "Mona", "light": "the moon", "note": "Never the same size two nights running.", "hour": "five", "coat": "blue", "tea": "lemon", "seat": "window"},
    "elmo": {"name": "Elmo", "light": "St Elmo's fire", "note": "Sits on top of masts in a storm.", "hour": "six", "coat": "blue", "tea": "honey", "seat": "ladder"},
    "dawn": {"name": "Dawn", "light": "the dawn", "note": "Comes every morning, asked or not.", "hour": "four", "coat": "yellow", "tea": "lemon", "seat": "ladder"},
    "halley": {"name": "Halley", "light": "the comet", "note": "Once in seventy-six years, and never late.", "hour": "five", "coat": "yellow", "tea": "honey", "seat": "fire"},
    "will": {"name": "Will", "light": "the will-o'-the-wisp", "note": "Walks the marsh at night. Never follow him.", "hour": "six", "coat": "yellow", "tea": "milk", "seat": "window"},
    "iris": {"name": "Iris", "light": "the rainbow", "note": "Wants rain and sun at once, or she won't come.", "hour": "four", "coat": "red", "tea": "honey", "seat": "window"},
    "bolt": {"name": "Bolt", "light": "the lightning", "note": "Gone before you hear him.", "hour": "five", "coat": "red", "tea": "milk", "seat": "ladder"},
    "aurora": {"name": "Aurora", "light": "the northern lights", "note": "Dances. Only ever where it is bitterly cold.", "hour": "six", "coat": "red", "tea": "lemon", "seat": "fire"},
}

# What is the same every night. "see" is one text, or two: the second from the moment the water is on the sand.
# "near" is the picture from close by, "alt" says what is on it for whoever can't see it.
PLACES = {
    "door": {"name": "The round door", "near": "door", "see": "A round door, and somebody's light coming out all the way round it. In the middle there is a slot, about the size of a calling card.",
             "alt": "A round iron door with brass rings, and pale light all the way round its edge. In the middle a slot the size of a calling card."},
    "ladder": {"name": "The ladder", "near": "ladder", "see": "The ladder goes up to a round door. There is a slot in it, about the size of a calling card.", "alt": "A wooden ladder against the wall, with flat rungs, wide enough to sit on."},
    "plate": {"name": "The brass plate", "near": "plate", "see": "House rules, in brass. He put them up himself, so he has to keep to them.",
              "alt": "A brass plate. House rules. Ask me anything but the name. Three of my answers will be lies. Show me the thing that proves it, and you shall have the truth. A question costs a step of tide, a wrong proof costs two. My door takes one card a night."},
    "window": {"name": "The window", "near": "window"},
    "jug": {"name": "The milk jug", "near": "sill"},
    "sill": {"name": "Lemons and honey", "near": "sill"},
    "clock": {"name": "The clock", "near": "clock"},
    "almanac": {"name": "The almanac", "near": "almanac"},
    "gauge": {"name": "The tide board", "see": "A float in a pipe, and a brass pointer that shows how far up the legs of the house the sea is. Eight is the floor."},
    "coats": {"name": "The coats", "near": "coats"},
    "basin": {"name": "The basin", "near": "coats"},
    "pipe": {"name": "The voice pipe", "see": "A brass pipe with a mouth like a trumpet. His voice comes down it, and yours goes up."},
    "chair": {"name": "The red chair by the fire", "near": "chair"},
    "stove": {"name": "The stove", "see": "The fire is going well. The kettle on top is only just too hot to touch."},
    "cat": {"name": "The cat", "near": "cat", "see": "The keeper's cat. She knows who came, and will say nothing.", "alt": "A ginger cat asleep on the hearth stone in the light of the fire."},
    "cards": {"name": "The table", "near": "cards", "see": "Two cups, washed up. A dish with nine calling cards, in no order: everybody he ever asks to supper. On the backs he has pencilled what each of them is like.",
              "alt": "A round table with a teapot, two cups and a dish of calling cards."},
    "seat": {"name": "The red chair by the window", "near": "seat", "see": "The other red chair. It stands where you can look out.", "alt": "A red chair with a striped cushion, turned towards the window."},
    "lamp": {"name": "The lamp", "see": "An ordinary lamp."},
}

NIGHTS = {
    1: {
        "name": "A wet Sunday",
        "when": "Sunday the 18th, ten past five in the afternoon",
        "guest": "iris",
        "shown": [],                                        # lights that anybody can see in his window: nobody would believe him if he blamed one of those
        "room": "The keeper's room in lamplight, on a wet afternoon. On the left a stove, a red chair and a cat. In the middle a table laid for tea under a window with rain on it. On the right two coats on hooks, a red one and a yellow one, a brass voice pipe, and a ladder up to a round door with light coming out all the way round it.",
        "evidence": [
            {"sign": "coat", "is": "red", "short": "The coat under GUESTS is red.",
             "where": {"coats": "The coat under GUESTS is red, and it is still dripping.", "basin": "What drips into that basin comes off a red coat, and it hangs on the hook for guests."}},
            {"sign": "hour", "not": ["six"], "short": "It wasn't six yet.",
             "where": {"clock": "It is ten past five. There hasn't been a six o'clock yet.", "almanac": "The sand is dry until twenty past five, and it isn't even that yet. Nobody has come at six today."}},
            {"sign": "tea", "not": ["lemon"], "short": "His lemons are candles.",
             "where": {"sill": "There isn't a lemon in the house. Those are candles."}},
            {"sign": "seat", "not": ["fire"], "short": "There is a pail on that chair.",
             "where": {"chair": "That pail has been filling up on the chair by the fire since the rain began. Nobody sat there."}},
        ],
        "places": {
            "window": {"see": ["Rain running down the glass. Beyond it there is sand, all the way out to the channel.", "Rain running down the glass. There is water where the sand was."],
                       "alt": "The window from close by, twelve panes with rain on them. Outside wet sand, the posts of an old jetty and a dark sky."},
            "jug": {"see": "A striped jug, about half full. There is nothing wrong with the milk.", "alt": "The window sill: a bowl of lemons, a jar of honey with a dipper in it and a striped milk jug. One of the lemons has a wick and has burnt halfway down."},
            "sill": {"see": "A jar of honey, open. And a bowl of lemons that somebody has made out of wax: one of them has been lit, and has burnt halfway down.",
                     "alt": "The window sill: a bowl of lemons, a jar of honey with a dipper in it and a striped milk jug. One of the lemons has a wick and has burnt halfway down."},
            "clock": {"see": ["Ten past five. You can hear it ticking.", "Ten past five, and ticking. The sea doesn't seem to go by it."], "alt": "A round clock in a brass case. Ten past five."},
            "almanac": {"see": "Today's page. The sand is dry from 3.20 until 5.20, and nobody can come on foot before that or after.",
                        "alt": "A tear-off almanac. Sunday 18. Low water 4.20. Sand dry from 3.20 until 5.20. Sun sets 5.58. New moon on Tuesday."},
            "coats": {"see": "The yellow coat under KEEPER is bone dry. The red one under GUESTS is dripping into a basin.", "alt": "Two coats on a rail. A red one on the hook marked GUESTS, dripping into a basin on the floor, and a yellow one on the hook marked KEEPER."},
            "basin": {"see": "A basin with rain in it. It stands under the red coat, which hangs on the hook for guests.", "alt": "Two coats on a rail. A red one on the hook marked GUESTS, dripping into a basin on the floor, and a yellow one on the hook marked KEEPER."},
            "chair": {"see": "A pail stands on the chair by the fire. The roof lets the rain in just there, and the pail is nearly full.", "alt": "The red chair by the stove, with a zinc pail standing on its seat, nearly full of water."},
            "stove": {"see": "The fire is going well. Now and then a drop comes through the roof and hisses on the plate."},
        },
        "outside": {
            "alt": "A small white house on tall stilts, alone on wet sand, in low sunlight under a dark wall of rain. The room at the top is lit by a pale light. Footprints lead up to the stairs.",
            "text": ["The sea has gone out and left a house you can walk to. Somebody did, before you: there are footprints going up to the stairs, and none coming back.",
                     "The keeper has a guest and won't say who. Ask him anything else, and three of his four answers will be lies. Show him the thing in his room that gives a lie away, and he owes you the truth.",
                     "Then put the right calling card in his round door. It takes only one. And don't be long: once the water is over the floor, he stops answering."]},
        "open": {
            "title": "Iris, both ends of her",
            "alt": "A round room of glass above the sea, with rain and low sun outside. Through the brass frame where the lamp should be stands a rainbow, too long for it, with a foot on the boards on either side.",
            "text": ["She came at four, hung her red coat up to drip, had honey in her tea and sat by the window to see whether the sun would come out. It did, and she has been standing up here ever since, on both sides of where the lamp used to be."],
            "says": ["“My lamp broke in the September gales,” says the keeper. “The ships still have to find the channel. So I ask one of them to supper, and I don't let them go till morning.”",
                     "“It was never coming for you, you know,” he says, and looks at the sea. “It's coming for her.”"],
            "go": "Let her out"},
        "home": {
            "title": "Home before dark",
            "alt": "The house with the sea round its legs. A rainbow goes up out of the water behind it, with a second, paler one beside it, and the room at the top is dark.",
            "text": "She goes up out of the water behind the last of the marker poles, all seven colours of her, and there is no light at the top of the house, for the first time since September.",
            "says": "She has left a sliver of it on the brass. “Eight more of those,” says the keeper, “and the lamp burns again.”"},
        "lost": {"alt": "The house in the rain with the sea right up to its floor and the pale light burning at the top. A small empty boat floats beside it.",
                 "text": "You go home by water, in the rain. Behind you the light at the top of the house burns on, whoever it is."},
        "flood": "The same room with the sea over the floor. The cat has moved to the dry chair, and some of the calling cards are floating.",
        "was": "She came at four in the red coat, had honey in her tea and sat by the window.",
        "quicker": "There was a quicker way to know. Rain and a low sun at the same time, and no rainbow in his window.",
        "missing": "And it was raining with the sun out, and there was no rainbow in his window.",
    },
    2: {
        "name": "A hard frost",
        "when": "Wednesday the 13th, ten to seven in the evening",
        "guest": "aurora",
        "shown": ["mona"],
        "room": "The keeper's room on a night of hard frost. The full moon stands in the window, one pane is broken, and snow has come in on the sill, on the floor and on the chair below it. On the left a stove, a red chair and a cat, in the middle the table. On the right one yellow coat, a brass voice pipe, and a ladder up to a round door with light coming out all the way round it.",
        "evidence": [
            {"sign": "hour", "is": "six", "short": "The sand was still under water.",
             "where": {"almanac": "The sand fell dry at twenty past five. At four and at five there was only sea out there."}},
            {"sign": "coat", "not": ["yellow"], "short": "What ran out of it was violet.",
             "where": {"basin": "What ran out of that coat has frozen violet. Red would do that, and so would blue. Yellow never did.", "coats": "What dripped from that hook is still in the basin, and it is violet. Red would do that, and so would blue. Yellow never did."}},
            {"sign": "tea", "not": ["milk"], "short": "The milk is frozen in one piece.",
             "where": {"jug": "That milk froze in one piece, with the cream still on it. Nobody has poured from it.", "sill": "The milk in that jug froze in one piece, with the cream still on it. Nobody has poured from it."}},
            {"sign": "seat", "not": ["window"], "short": "There is snow on that chair.",
             "where": {"seat": "The snow on that chair is as deep as a cushion and as smooth as when it fell. Nobody sat there.", "window": "The pane above that chair is out, and the snow lies on the seat as it fell. Nobody sat there."}},
        ],
        "places": {
            "window": {"see": ["Ice flowers on the glass, and one pane gone altogether. The full moon is out over the sand.", "Ice flowers on the glass, and one pane gone altogether. The full moon is out, and there is water under it now."],
                       "alt": "The window from close by. Ice flowers grow on the panes, and one of the lower ones is broken. Outside the full moon and the stars over the sand."},
            "jug": {"see": "The milk has frozen and grown right up out of the jug, in one piece, with the cream still on top.", "alt": "The window sill with snow on it: a bowl of lemons, a jar of honey with a dipper in it, and a striped jug with a column of frozen milk standing out of its mouth."},
            "sill": {"see": "Lemons, real ones, and a jar of honey too stiff to stir. Next to them the milk has frozen and grown up out of its jug.", "alt": "The window sill with snow on it: a bowl of lemons, a jar of honey with a dipper in it, and a striped jug with a column of frozen milk standing out of its mouth."},
            "clock": {"see": ["Ten to seven. It ticks a little slower in the cold.", "Ten to seven, and ticking. The sea doesn't seem to go by it."], "alt": "A round clock in a brass case. Ten to seven."},
            "almanac": {"see": "Today's page. The sand is dry from 5.20 until 7.10, and nobody can come on foot before that or after.",
                        "alt": "A tear-off almanac. Wednesday 13. Low water 6.15. Sand dry from 5.20 until 7.10. Sun sets 4.15. Full moon, rises 3.58."},
            "coats": {"see": "The keeper's yellow coat, and next to it an empty hook. Whoever came has asked for their coat back, and one can see why. The basin is still there.",
                      "alt": "A rail with a yellow coat on the hook marked KEEPER. The hook marked GUESTS is empty, and under it stands a basin with violet ice in it."},
            "basin": {"see": "It stands under the hook for guests. What dripped into it has frozen, and the ice is violet: whatever hung here, the dye runs.",
                      "alt": "A rail with a yellow coat on the hook marked KEEPER. The hook marked GUESTS is empty, and under it stands a basin with violet ice in it."},
            "chair": {"see": "The chair by the fire. It would be the warm one.", "alt": "The red chair by the stove, with a striped cushion and one new leg that hasn't been painted yet."},
            "stove": {"see": "The fire is doing what it can."},
            "cat": {"see": "The keeper's cat, as close to the stove as a cat can lie without being cooked. She knows who came, and will say nothing."},
            "seat": {"see": "The chair by the window, with a cushion on it that turns out to be snow. It has come in at the broken pane.", "alt": "The red chair by the window. A smooth heap of snow lies on its seat, and more on the floor round it. In the window above a pane is missing."},
        },
        "outside": {
            "alt": "The house on stilts at night, on frozen sand, under a full moon with a ring round it. There is snow on the roof, and the room at the top is lit by a pale light. Footprints lead up to the stairs.",
            "text": ["The sand is frozen so hard that it rings. There are footprints again, going up to the stairs and not coming back, and one of the keeper's windows is broken.",
                     "He has somebody else upstairs tonight, and somebody else to blame for it. The rules on his wall are the same: four questions, three lies, one card."]},
        "open": {
            "title": "Aurora, folded to fit",
            "alt": "A round room of glass under the moon. Through the brass frame where the lamp should be, and from wall to wall, hang the northern lights, green below and violet above.",
            "text": ["She came at six in a red coat that isn't colour-fast, took lemon in her tea and sat by the fire, and said it was far too warm. Then she went up the ladder, and there wasn't room for half of her."],
            "says": ["“She is too big for the house,” says the keeper. “But they could see her from as far out as the ice. One ship came in only to ask what I was burning.”",
                     "“I didn't think you'd come out in this,” he says after a while. “I put the second cup out all the same.”"],
            "go": "Let her out"},
        "home": {
            "title": "All over the sky",
            "alt": "The house with snow on its roof and the sea round its legs. Green and violet curtains of northern light hang over it from one side of the sky to the other, and the room at the top is dark.",
            "text": "It takes a good while before all of her is out. Then she shakes herself, from one end of the sky to the other, and the fish on the roof turns green.",
            "says": "Another sliver of light on the brass. “Seven more,” says the keeper. “You may as well know where I keep the sugar.”"},
        "lost": {"alt": "The house in the moonlight with the sea right up to its floor and the pale light burning at the top. A small empty boat floats beside it.",
                 "text": "You row home with your sleeves over your hands. Behind you the light at the top of the house burns on, whoever it is."},
        "flood": "The same room with the sea over the floor. The cat has moved to the chair by the stove, and some of the calling cards are floating.",
        "was": "She came at six in the red coat, had tea with lemon and sat by the fire.",
        "quicker": "There was a quicker way to know. A night as cold and clear as that one, and nothing in his window but the moon and the stars.",
        "missing": "And it was as cold and clear a night as there ever is, with nothing in his window but the moon and the stars.",
    },
    3: {
        "name": "Before breakfast",
        "when": "Friday the 28th, twenty to six in the morning",
        "guest": "dawn",
        "shown": [],
        "room": "The keeper's room in lamplight, and a sky full of stars in the window. On the left a stove, a red chair and a cat. In the middle the table with the remains of a breakfast. On the right one yellow coat, a brass voice pipe, and a ladder with a cup and saucer on one of its rungs, up to a round door with light coming out all the way round it.",
        "evidence": [
            {"sign": "seat", "is": "ladder", "short": "The cup is still on the ladder.",
             "where": {"ladder": "Your guest's cup is still standing on the ladder. That is where they had their tea."}},
            {"sign": "hour", "not": ["six"], "short": "It wasn't six yet.",
             "where": {"clock": "It is twenty to six. There hasn't been a six o'clock yet this morning.", "almanac": "The sand is dry until ten to six, and it isn't even that yet. Nobody has come at six this morning."}},
            {"sign": "coat", "not": ["blue"], "short": "The cat has a bit of it.",
             "where": {"cat": "That wool never came off an oilskin, so it came off your guest. By the fire it looks orange. Red would, and yellow would. Blue never would."}},
            {"sign": "tea", "not": ["honey"], "short": "The honey has never been opened.",
             "where": {"sill": "The wax on that jar is whole. Nobody has had honey out of it."}},
        ],
        "places": {
            "door": {"see": "A round door, and somebody's light coming out all the way round it. In the middle there is a slot, about the size of a calling card."},
            "ladder": {"see": "Somebody has left a cup and saucer on the ladder, three rungs up.", "alt": "A wooden ladder with flat rungs. A cup and saucer stand on the third."},
            "window": {"see": ["Stars, right down to the sea. Three fishing boats have their lamps lit and aren't going anywhere.", "Stars, right down to the sea, and now the sea has come in to meet them. The three fishing boats haven't moved."],
                       "alt": "The window from close by. Outside it is night, with the stars out and the lamps of three fishing boats on the water."},
            "jug": {"see": "A striped jug, about half full. There is nothing wrong with the milk.", "alt": "The window sill: a bowl of lemons, a jar of honey with a cloth tied over it and a red wax seal, and a striped milk jug."},
            "sill": {"see": "A bowl of lemons, and a jar of honey with a cloth tied over it. The wax on the knot is whole.", "alt": "The window sill: a bowl of lemons, a jar of honey with a cloth tied over it and a red wax seal, and a striped milk jug."},
            "clock": {"see": ["Twenty to six. You can hear it ticking.", "Twenty to six, and ticking. The sea doesn't seem to go by it."], "alt": "A round clock in a brass case. Twenty to six."},
            "almanac": {"see": "Today's page. The sand is dry from 3.40 until 5.50, and nobody can come on foot before that or after.",
                        "alt": "A tear-off almanac. Friday 28. Low water 4.45. Sand dry from 3.40 until 5.50. Sun rises 4.51. New moon, none to be seen."},
            "coats": {"see": "The keeper's yellow oilskin, bone dry. The hook for guests is empty.", "alt": "A rail with a yellow oilskin on the hook marked KEEPER. The hook marked GUESTS is empty."},
            "chair": {"see": "The chair by the fire. The cushion has cat on it, but no cat.", "alt": "The red chair by the stove, with a striped cushion and one new leg that hasn't been painted yet."},
            "cat": {"see": "The cat has caught something: a bit of wool. In the light of the fire it looks orange.", "alt": "A ginger cat asleep on the hearth stone in the light of the fire, and in front of her a little tangle of orange wool."},
            "cards": {"see": "The keeper has had his breakfast: one egg. Beside it a dish with nine calling cards, in no order: everybody he ever asks in. On the backs he has pencilled what each of them is like.",
                      "alt": "A round table with a teapot, a cup, an egg cup with an eaten egg in it and a dish of calling cards."},
        },
        "without": ["basin"],                               # what isn't in the room at all tonight
        "outside": {
            "alt": "The house on stilts at night, on dark sand, under a sky full of stars. Far out two fishing boats have their lamps lit. The room at the top is lit by a pale light. Footprints lead up to the stairs.",
            "text": ["You couldn't sleep, which is just as well. It is twenty to six in the morning, the sand is bare, and there are footprints going up to his stairs.",
                     "The keeper has only just had his breakfast. He has somebody new upstairs, somebody new to blame, and he will be worse than usual."]},
        "open": {
            "title": "Dawn, late for work",
            "alt": "A round room of glass, and all the stars outside. In the brass frame where the lamp should be lies the dawn: a line of gold light as long as the room, with rose and violet over it.",
            "text": ["She came at four in the yellow coat, on her way to work, and had tea with lemon on the third rung of the ladder because she was only stopping for a minute. The stars have been waiting for her ever since, and so have the boats."],
            "says": ["“Everybody was going to want her back,” says the keeper. “I only thought: an hour. They could all see so well.”",
                     "“Go on, then, let her out. I should like to see it come up, for once. I never do. I am always minding the lamp.”"],
            "go": "Let her out"},
        "home": {
            "title": "Good morning",
            "alt": "The house with the sea round its legs, against a sunrise: gold on the horizon, then rose, then violet, with the light on the undersides of the clouds. The room at the top is dark.",
            "text": "It all comes up at once, to make up for the time. The boats put out their lamps and go in. The keeper stands on his steps in his socks and says nothing for quite a while.",
            "says": "Then: “Six more.” And then: “Milk, or lemon?”"},
        "lost": {"alt": "The house in the dark with the sea right up to its floor and the pale light burning at the top. A small empty boat floats beside it.",
                 "text": "You row home by the stars. There are a great many of them, for the time of day. Behind you the light at the top of the house burns on, whoever it is."},
        "flood": "The same room with the sea over the floor. The cat has moved to the dry chair, and some of the calling cards are floating.",
        "was": "She came at four in the yellow coat, had tea with lemon and sat on the ladder.",
        "quicker": "There was a quicker way to know. The almanac has the sun up at 4.51, his clock said twenty to six, and outside it was the middle of the night.",
        "missing": "And the almanac had the sun up at 4.51, his clock said twenty to six, and there was nothing in his window but stars.",
    },
}

LAST = max(NIGHTS)


def place(night: int, key: str) -> dict:
    """A thing in the room as it is on this night."""
    return {**PLACES[key], **NIGHTS[night]["places"].get(key, {})}


def places(night: int) -> dict:
    return {key: place(night, key) for key in PLACES if key not in NIGHTS[night].get("without", ())}
