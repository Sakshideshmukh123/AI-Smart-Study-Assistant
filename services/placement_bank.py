"""Questions for the placement tests. They need no AI.

Number questions are made from templates with new values each time, and the answer is calculated.
The other questions are written by hand. The correct option is always listed first and mixed later.
"""

import random
from fractions import Fraction
from math import comb

APTITUDE, REASONING, VERBAL = "Quantitative aptitude", "Logical reasoning", "Verbal ability"


def _options(rng: random.Random, answer, *wrong, unit: str = "", money: bool = False) -> list[str]:
    """The answer first, then three different wrong values."""
    def show(value) -> str:
        value = Fraction(value).limit_denominator(1000)
        number = str(value.numerator) if value.denominator == 1 else f"{float(value):.2f}".rstrip("0").rstrip(".")
        return f"Rs {number}" if money else f"{number}{unit}"

    shown, step = [show(answer)], 1
    for value in rng.sample(wrong, len(wrong)):
        if value > 0 and show(value) not in shown:
            shown.append(show(value))
    while len(shown) < 4:
        if (other := show(answer + step)) not in shown:
            shown.append(other)
        step += 1
    return shown[:4]


def _percentage(r):
    base, up, down = r.choice([200, 400, 500, 800]), r.choice([10, 20, 25, 50]), r.choice([10, 20, 25])
    answer = Fraction(base * (100 + up) * (100 - down), 10_000)
    return ("Percentages", f"A price of Rs {base} is raised by {up}% and then reduced by {down}%. What is the final price?",
            _options(r, answer, Fraction(base * (100 + up - down), 100), base, answer + 10, money=True),
            f"{base} × {1 + up / 100:g} × {1 - down / 100:g} = {float(answer):g}. The two changes cannot simply be added.")


def _profit(r):
    cost, gain = r.choice([240, 300, 450, 600, 750]), r.choice([10, 20, 30, 40])
    answer = Fraction(cost * (100 + gain), 100)
    return ("Profit and loss", f"An item bought for Rs {cost} is sold at a profit of {gain}%. What is the selling price?",
            _options(r, answer, cost + gain, Fraction(cost * (100 - gain), 100), answer + 15, money=True), f"Selling price = {cost} × {100 + gain}/100 = {float(answer):g}.")


def _work(r):
    a, b = r.choice([(10, 15), (12, 24), (20, 30), (6, 12), (15, 30), (12, 36)])
    answer = Fraction(a * b, a + b)
    return ("Time and work", f"A finishes a job in {a} days and B in {b} days. How many days do they need together?",
            _options(r, answer, Fraction(a + b, 2), a + b, abs(b - a), unit=" days"), f"Together they do 1/{a} + 1/{b} of the job each day, so they need {a * b}/{a + b} = {float(answer):g} days.")


def _train(r):
    length, speed = r.choice([120, 150, 180, 240, 300]), r.choice([36, 54, 72, 90])
    metres = Fraction(speed * 5, 18)
    return ("Speed and distance", f"A train {length} m long runs at {speed} km/h. How many seconds does it need to pass a pole?",
            _options(r, length / metres, Fraction(length, speed), length / metres * 2, length / metres + 3, unit=" s"),
            f"{speed} km/h is {float(metres):g} m/s. Time = {length} ÷ {float(metres):g} = {float(length / metres):g} s.")


def _average_speed(r):
    a, b = r.choice([(40, 60), (30, 60), (20, 30), (60, 90), (40, 120)])
    answer = Fraction(2 * a * b, a + b)
    return ("Speed and distance", f"A car goes to a city at {a} km/h and returns on the same road at {b} km/h. What is its average speed?",
            _options(r, answer, Fraction(a + b, 2), a, b, unit=" km/h"), f"For equal distances, average speed = 2ab/(a + b) = {float(answer):g} km/h, not the simple average.")


def _average(r):
    n, mean, left = r.choice([5, 6, 8, 10]), r.randint(20, 60), r.randint(2, 5)
    answer = mean + (n - 1) * left
    return ("Averages", f"The average of {n} numbers is {mean}. When one number is removed, the average becomes {mean - left}. Which number was removed?",
            _options(r, answer, mean + left, mean - left, answer + n), f"{n} × {mean} − {n - 1} × {mean - left} = {answer}.")


def _ratio(r):
    a, b, part = r.choice([2, 3, 4]), r.choice([5, 7]), r.choice([60, 80, 120, 150])
    return ("Ratio and proportion", f"Rs {(a + b) * part} is divided between two people in the ratio {a}:{b}. How much does the second person get?",
            _options(r, b * part, a * part, (a + b) * part // 2, (b - a) * part, money=True), f"One part is {part}, so {b} parts are {b * part}.")


def _simple_interest(r):
    p, rate, years = r.choice([2000, 5000, 8000, 10_000]), r.choice([5, 6, 8, 10]), r.choice([2, 3, 4])
    answer = p * rate * years // 100
    return ("Interest", f"What is the simple interest on Rs {p} at {rate}% a year for {years} years?",
            _options(r, answer, p * rate // 100, answer + p // 50, answer * 2, money=True), f"Interest = P × R × T / 100 = {answer}.")


def _compound_interest(r):
    p, rate = r.choice([1000, 2000, 5000, 10_000]), r.choice([10, 20])
    answer = Fraction(p * (100 + rate) ** 2, 10_000) - p
    return ("Interest", f"What is the compound interest on Rs {p} at {rate}% a year for 2 years, compounded yearly?",
            _options(r, answer, Fraction(2 * p * rate, 100), answer + p // 20, Fraction(p * rate, 100), money=True), f"{p} × {1 + rate / 100:g}² − {p} = {float(answer):g}.")


def _balls(r):
    red, blue = r.choice([(3, 5), (4, 6), (5, 3), (4, 5)])
    answer, total = Fraction(comb(red, 2), comb(red + blue, 2)), red + blue
    wrong = [Fraction(red, total), Fraction(red * red, total * total), Fraction(comb(blue, 2), comb(total, 2)), Fraction(2, total)]
    shown = list(dict.fromkeys(f"{f.numerator}/{f.denominator}" for f in [answer, *wrong, Fraction(1, total), Fraction(1, 2)]))
    return ("Probability", f"A bag has {red} red and {blue} blue balls. Two are taken together at random. What is the probability that both are red?",
            shown[:4], f"C({red},2) / C({total},2) = {comb(red, 2)}/{comb(total, 2)} = {shown[0]}.")


def _committee(r):
    men, women = r.choice([(5, 4), (6, 4), (5, 3), (6, 5)])
    answer = comb(men, 2) * comb(women, 1)
    return ("Permutations and combinations", f"In how many ways can 2 men and 1 woman be chosen from {men} men and {women} women?",
            _options(r, answer, comb(men + women, 3), comb(men, 2) + women, men * women), f"C({men},2) × C({women},1) = {comb(men, 2)} × {women} = {answer}.")


def _ages(r):
    son, times, later = r.choice([8, 10, 12]), r.choice([3, 4]), r.choice([4, 5, 6])
    answer = son * times + later
    return ("Ages", f"A mother is {times} times as old as her son. Their ages add up to {son * (times + 1)} years. How old will she be in {later} years?",
            _options(r, answer, son * times, son + later, answer + later, unit=" years"), f"The son is {son} and the mother is {son * times}. In {later} years she will be {answer}.")


def _pipes(r):
    fill, empty = r.choice([(6, 12), (4, 12), (10, 15), (8, 24), (12, 20)])
    answer = Fraction(fill * empty, empty - fill)
    return ("Pipes and cisterns", f"One pipe fills a tank in {fill} hours and another empties it in {empty} hours. Both are open. How long does the empty tank need to fill?",
            _options(r, answer, Fraction(fill * empty, fill + empty), fill + empty, empty - fill, unit=" hours"), f"1/{fill} − 1/{empty} = 1/{float(answer):g}, so it takes {float(answer):g} hours.")


def _series(r):
    start, step = r.randint(2, 9), r.randint(2, 5)
    kind = r.choice(["growing", "double", "squares"])
    if kind == "growing":
        numbers = [start]
        for i in range(5):
            numbers.append(numbers[-1] + step * (i + 1))
        why = f"The differences are multiples of {step}: {', '.join(str(step * (i + 1)) for i in range(5))}."
    elif kind == "double":
        numbers = [start]
        for _ in range(5):
            numbers.append(numbers[-1] * 2 + step)
        why = f"Each number is twice the one before it, plus {step}."
    else:
        numbers = [(start + i) ** 2 + step for i in range(6)]
        why = f"The numbers are squares plus {step}: {start}² + {step}, {start + 1}² + {step} and so on."
    gap = numbers[-1] - numbers[-2]
    return ("Number series", f"Find the next number: {', '.join(map(str, numbers[:5]))}, ?", _options(r, numbers[5], numbers[5] + step, numbers[5] - 1, numbers[5] + gap // 2 + 1), why)


def _coding(r):
    word, shift = r.choice(["TRAIN", "PLANT", "CLOUD", "BRICK", "STONE", "GREEN"]), r.choice([1, 2, 3])
    other = r.choice([w for w in ["MOTOR", "LASER", "POWER", "INPUT", "FLUID"]])
    move = lambda text, by: "".join(chr((ord(c) - 65 + by) % 26 + 65) for c in text)  # noqa: E731
    return ("Coding and decoding", f"In a code, {word} is written as {move(word, shift)}. How is {other} written?",
            [move(other, shift), move(other, shift + 1), move(other, -shift), move(other, shift)[::-1]], f"Each letter moves {shift} {'place' if shift == 1 else 'places'} forward in the alphabet.")


def _direction(r):
    a, b = r.choice([(3, 4), (6, 8), (5, 12), (9, 12), (8, 15)])
    return ("Directions", f"Ravi walks {a} km north, then {b} km east. How far is Ravi from the start, in a straight line?",
            _options(r, int((a * a + b * b) ** 0.5), a + b, abs(b - a), b, unit=" km"), f"By Pythagoras, √({a}² + {b}²) = {int((a * a + b * b) ** 0.5)} km.")


def _ranking(r):
    left, right = r.randint(7, 15), r.randint(8, 18)
    return ("Ordering", f"In a row, Meera is {left}th from the left and {right}th from the right. How many people are in the row?",
            _options(r, left + right - 1, left + right, left + right + 1, left + right - 2), f"{left} + {right} − 1 = {left + right - 1}, because Meera is counted twice.")


QUANT = [_percentage, _profit, _work, _train, _average_speed, _average, _ratio, _simple_interest, _compound_interest, _balls, _committee, _ages, _pipes]
LOGIC = [_series, _coding, _direction, _ranking]

# (topic, question, correct option, three wrong options, explanation)
WRITTEN_LOGIC = [
    ("Blood relations", "Pointing to a photo, Asha says, “He is the son of my grandfather's only son.” How is the person in the photo related to Asha?", "Brother", "Father", "Uncle", "Cousin", "The only son of Asha's grandfather, on the father's side, is Asha's father. His son is Asha's brother."),
    ("Blood relations", "P is the brother of Q. Q is the sister of R. R is the father of S. How is P related to S?", "Uncle", "Father", "Grandfather", "Brother", "P and R are siblings, and R is the father of S. So P is the uncle of S."),
    ("Syllogisms", "All engineers are graduates. Some graduates are musicians. Which conclusion must be true?", "Some graduates are engineers, if there are any engineers", "Some engineers are musicians", "All graduates are engineers", "No engineer is a musician", "The musicians may all be graduates who are not engineers, so nothing certain links engineers and musicians."),
    ("Syllogisms", "No circuit is a program. All loops are programs. Which conclusion must be true?", "No loop is a circuit", "Some loops are circuits", "All programs are loops", "Some circuits are loops", "Every loop is a program, and no program is a circuit."),
    ("Odd one out", "Which one does not belong with the others?", "Python", "Oracle", "MySQL", "PostgreSQL", "Python is a programming language. The others are database systems."),
    ("Odd one out", "Which number does not belong: 27, 64, 125, 144?", "144", "27", "64", "125", "27, 64 and 125 are cubes. 144 is a square only."),
    ("Seating", "A, B, C and D sit in a row. B is next to A and next to C. D is at the right end, next to C. Who sits at the left end?", "A", "B", "C", "It cannot be known", "D is last and C is beside D. B is beside C and A, so the order is A, B, C, D."),
    ("Clocks", "What is the smaller angle between the hands of a clock at 3:30?", "75°", "90°", "105°", "60°", "The minute hand is at 180° and the hour hand at 105°."),
    ("Calendars", "If 1 January of a year that is not a leap year is a Monday, which day is 31 December of that year?", "Monday", "Tuesday", "Sunday", "Saturday", "365 days are 52 weeks and 1 day, so the year ends on the day it began."),
    ("Statements and assumptions", "“Use our app to save time on every booking.” Which assumption does this advertisement make?", "People value saving time", "All other apps are slow", "Booking is free", "Everyone owns a computer", "The message persuades only if readers care about time."),
    ("Data sufficiency", "Is x greater than y? (1) x − y = 4. (2) x + y = 10.", "Statement 1 alone is enough", "Statement 2 alone is enough", "Both are needed", "Both together are not enough", "x − y = 4 already shows that x is greater."),
    ("Puzzles", "Three boxes are labelled Apples, Oranges and Mixed. Every label is wrong. From which box do you take one fruit to find all the contents?", "Mixed", "Apples", "Oranges", "Any box", "The box labelled Mixed holds only one kind, so one fruit tells you its content. The rest follows."),
]
WRITTEN_VERBAL = [
    ("Grammar", "Choose the correct sentence.", "Neither of the answers is correct.", "Neither of the answers are correct.", "Neither of the answer is correct.", "Neither of answers were correct.", "“Neither” is singular, so it takes “is”."),
    ("Grammar", "Choose the correct sentence.", "She has been working here since 2021.", "She is working here since 2021.", "She works here from 2021.", "She has been working here for 2021.", "An action that began in the past and continues takes the present perfect continuous with “since”."),
    ("Grammar", "Fill in the blank: The team ______ its report before the meeting began.", "had finished", "has finished", "finish", "have finished", "The earlier of two past actions takes the past perfect."),
    ("Prepositions", "Fill in the blank: She is good ______ explaining difficult ideas.", "at", "in", "on", "with", "The usual phrase is “good at”."),
    ("Prepositions", "Fill in the blank: The results depend ______ the quality of the data.", "on", "of", "from", "in", "“Depend” is followed by “on”."),
    ("Synonyms", "Which word is closest in meaning to “concise”?", "Brief", "Careless", "Detailed", "Confusing", "Concise means short and clear."),
    ("Synonyms", "Which word is closest in meaning to “mitigate”?", "Reduce", "Increase", "Ignore", "Repeat", "To mitigate a risk is to make it less severe."),
    ("Antonyms", "Which word is the opposite of “scarce”?", "Abundant", "Rare", "Costly", "Hidden", "Scarce means in short supply."),
    ("Antonyms", "Which word is the opposite of “obsolete”?", "Current", "Ancient", "Broken", "Simple", "Obsolete means no longer used."),
    ("Spelling", "Which word is spelled correctly?", "Accommodate", "Acommodate", "Accomodate", "Acomodate", "Accommodate has a double c and a double m."),
    ("Sentence order", "Put in order: (P) so the release was delayed (Q) the testers found a serious defect (R) on the last day", "R, Q, P", "P, Q, R", "Q, P, R", "P, R, Q", "“On the last day the testers found a serious defect, so the release was delayed.”"),
    ("Reading", "“The new pump uses less power but costs more to buy. Over three years, the savings exceed the extra cost.” What can be concluded?", "The new pump is cheaper over three years", "The new pump is cheaper to buy", "The old pump is more efficient", "The new pump lasts only three years", "The savings are larger than the extra price within three years."),
    ("Idioms", "“The project is back to square one” means that the project", "must start again", "is almost finished", "is now square", "has a new owner", "The idiom means returning to the beginning."),
    ("Word choice", "Fill in the blank: The new policy will ______ every employee.", "affect", "effect", "affection", "effective", "“Affect” is the verb. “Effect” is usually the noun."),
]

TECHNICAL = {
    "Computer and IT": [
        ("Data structures", "Which data structure is used by breadth-first search?", "Queue", "Stack", "Heap", "Hash table", "BFS visits nodes in the order they were found, which is first in, first out."),
        ("Data structures", "What is the worst-case time to search in an unbalanced binary search tree with n nodes?", "O(n)", "O(log n)", "O(1)", "O(n log n)", "If the keys arrive in sorted order, the tree becomes a list."),
        ("Data structures", "Which operation is O(1) in a singly linked list when only the head is known?", "Insert at the head", "Delete the last node", "Find a value", "Insert before the last node", "Only the head pointer changes."),
        ("Data structures", "Postfix form of A + B * C is", "A B C * +", "A B + C *", "A B * C +", "+ A * B C", "Multiplication is done first, so B C * comes before +."),
        ("Algorithms", "What is the average time complexity of quick sort?", "O(n log n)", "O(n²)", "O(n)", "O(log n)", "Good pivots give about log n levels with n work on each. The worst case is O(n²)."),
        ("Algorithms", "Which algorithm fails when a graph has negative edge weights?", "Dijkstra's algorithm", "Bellman-Ford algorithm", "Floyd-Warshall algorithm", "Depth-first search", "Dijkstra never revisits a finished node, so a later negative edge is missed."),
        ("Algorithms", "Which method does the 0/1 knapsack problem usually need for the best answer?", "Dynamic programming", "Greedy by weight", "Binary search", "Divide and conquer without memory", "Greedy choices can miss the best combination."),
        ("Operating systems", "Which is NOT a necessary condition for deadlock?", "Preemption", "Mutual exclusion", "Hold and wait", "Circular wait", "The condition is no preemption."),
        ("Operating systems", "Spending more time on paging than on running processes is called", "thrashing", "segmentation", "spooling", "swapping out", "It happens when processes have too few frames."),
        ("Operating systems", "Threads of one process share", "the heap and global data", "the stack", "the registers", "the program counter", "Each thread has its own stack, registers and program counter."),
        ("Databases", "A table has no partial dependency but has a transitive dependency. What is its highest normal form?", "2NF", "1NF", "3NF", "BCNF", "3NF also needs transitive dependencies to be removed."),
        ("Databases", "Which SQL clause filters groups after GROUP BY?", "HAVING", "WHERE", "ORDER BY", "DISTINCT", "WHERE filters rows before grouping."),
        ("Databases", "Which ACID property keeps committed data after a crash?", "Durability", "Atomicity", "Isolation", "Consistency", "Durable changes survive a failure."),
        ("Databases", "Which join keeps every row of the left table?", "LEFT JOIN", "INNER JOIN", "CROSS JOIN", "RIGHT JOIN", "Rows without a match get NULL in the right columns."),
        ("Networks", "Which layer of the OSI model does routing?", "Network layer", "Transport layer", "Data link layer", "Session layer", "Routers forward packets with network addresses."),
        ("Networks", "How many usable host addresses does a /26 IPv4 subnet have?", "62", "64", "30", "126", "6 host bits give 64 addresses, minus the network and broadcast addresses."),
        ("Networks", "Which protocol finds a MAC address from an IP address?", "ARP", "DNS", "DHCP", "ICMP", "ARP asks the local network who has the IP address."),
        ("Programming", "Choosing an overridden method while the program runs is called", "runtime polymorphism", "overloading", "encapsulation", "compile-time binding", "The type of the object decides which method runs."),
        ("Programming", "What does this C code print?\nint a = 5; printf(\"%d\", a++ + 1);", "6", "7", "5", "Nothing", "a++ gives 5 and increases a afterwards, so 5 + 1 is printed."),
        ("Programming", "Which Python type cannot be changed after it is created?", "tuple", "list", "dict", "set", "Tuples are immutable."),
    ],
    "Electronics and Telecommunication": [
        ("Devices", "A Zener diode used as a voltage regulator works in", "reverse breakdown", "forward bias", "cut-off", "saturation", "Its voltage stays nearly constant in breakdown."),
        ("Devices", "In which region does a BJT work as an amplifier?", "Active", "Saturation", "Cut-off", "Breakdown", "Saturation and cut-off are used for switching."),
        ("Analog circuits", "The gain of an inverting op-amp with Rf = 100 kΩ and R1 = 10 kΩ is", "−10", "10", "11", "−11", "Gain = −Rf/R1."),
        ("Analog circuits", "An ideal op-amp has", "infinite input resistance and zero output resistance", "zero input resistance and infinite output resistance", "unity gain", "infinite output resistance", "So it takes no input current and drives any load."),
        ("Digital", "How many flip-flops does a mod-10 counter need?", "4", "3", "5", "10", "2³ = 8 is too few and 2⁴ = 16 is enough."),
        ("Digital", "Which gates are universal?", "NAND and NOR", "AND and OR", "XOR and XNOR", "NOT and AND", "Any logic function can be built from either alone."),
        ("Signals", "To avoid aliasing, a signal with a highest frequency of 4 kHz must be sampled at more than", "8 kHz", "4 kHz", "2 kHz", "16 kHz", "The rate must exceed twice the highest frequency."),
        ("Signals", "Convolution in time corresponds to which operation in frequency?", "Multiplication", "Addition", "Convolution", "Division", "This is the convolution property of the Fourier transform."),
        ("Communication", "The total sideband power in AM is greatest, without distortion, at a modulation index of", "1", "0", "0.5", "2", "Above 1 the signal is over-modulated."),
        ("Communication", "How many bits does one QPSK symbol carry?", "2", "1", "4", "8", "Four phases represent two bits."),
        ("Microcontrollers", "How many 16-bit timers does a standard 8051 have?", "2", "1", "3", "4", "They are Timer 0 and Timer 1."),
        ("Microcontrollers", "How wide is the address bus of the 8085?", "16 bits", "8 bits", "20 bits", "32 bits", "It can address 64 KB."),
    ],
    "Electrical": [
        ("Circuits", "Maximum power reaches the load when the load resistance equals", "the Thevenin resistance", "zero", "infinity", "twice the Thevenin resistance", "This is the maximum power transfer theorem."),
        ("Circuits", "At resonance, a series RLC circuit has", "minimum impedance", "maximum impedance", "zero current", "a leading power factor", "The reactances cancel, so the impedance equals R."),
        ("Machines", "A transformer core is laminated to reduce", "eddy current loss", "copper loss", "hysteresis loss", "friction loss", "Thin insulated sheets limit eddy currents."),
        ("Machines", "A 4-pole, 50 Hz induction motor has a synchronous speed of", "1500 rpm", "3000 rpm", "1000 rpm", "750 rpm", "Ns = 120f/P = 1500 rpm."),
        ("Machines", "Why must a DC series motor not run without load?", "Its speed becomes dangerously high", "It does not start", "Its torque becomes too high", "Its field burns", "With little current the flux is small, so the speed rises sharply."),
        ("Power systems", "Power is transmitted at high voltage mainly to", "reduce line losses", "increase current", "improve frequency", "avoid transformers", "For the same power, a higher voltage means less current and less I²R loss."),
        ("Power systems", "A rise of receiving-end voltage above the sending-end voltage at light load is the", "Ferranti effect", "skin effect", "corona effect", "proximity effect", "The charging current of the line capacitance causes it."),
        ("Control", "A system is stable if all its closed-loop poles lie in the", "left half of the s-plane", "right half of the s-plane", "imaginary axis", "origin", "Such poles give responses that die out."),
        ("Control", "Integral control mainly removes", "steady state error", "overshoot", "noise", "delay", "It acts until the error becomes zero."),
        ("Power electronics", "Once an SCR conducts, its gate", "has no control over turning it off", "turns it off", "must stay on", "reverses the current", "The current must fall below the holding current."),
    ],
    "Mechanical": [
        ("Thermodynamics", "A Carnot engine works between 600 K and 300 K. Its efficiency is", "50%", "100%", "33%", "25%", "1 − 300/600 = 0.5."),
        ("Thermodynamics", "In a reversible adiabatic process, which property stays constant?", "Entropy", "Temperature", "Pressure", "Enthalpy", "Such a process is isentropic."),
        ("Strength of materials", "The area under the elastic part of a stress-strain curve gives", "modulus of resilience", "toughness", "ductility", "hardness", "It is the energy stored without permanent change."),
        ("Strength of materials", "For a simply supported beam with a point load at the centre, the maximum bending moment is", "WL/4", "WL/2", "WL/8", "WL", "Each reaction is W/2, and the moment is W/2 × L/2."),
        ("Fluid mechanics", "Pipe flow is usually laminar when the Reynolds number is below about", "2000", "4000", "10,000", "500", "Between about 2000 and 4000 the flow is in transition."),
        ("Fluid mechanics", "Cavitation in a pump occurs when local pressure falls below", "vapour pressure", "atmospheric pressure", "gauge pressure", "total pressure", "Vapour bubbles form and collapse, which damages the surface."),
        ("Manufacturing", "Which process uses a non-consumable tungsten electrode?", "TIG welding", "MIG welding", "Arc welding with a coated rod", "Spot welding", "TIG stands for tungsten inert gas."),
        ("Manufacturing", "Extra material left on a casting for finishing is the", "machining allowance", "draft allowance", "shrinkage allowance", "distortion allowance", "It is removed to reach the final size."),
        ("Theory of machines", "A flywheel is used to", "reduce changes of speed in a cycle", "control the mean speed", "balance masses", "increase power", "The governor controls the mean speed when the load changes."),
        ("Heat transfer", "Fins are added to a surface to", "increase heat transfer area", "raise the temperature", "reduce convection", "increase thermal resistance", "More area passes more heat to the fluid."),
    ],
    "Civil": [
        ("Concrete", "A lower water-cement ratio, with enough workability, gives concrete with", "higher strength", "lower strength", "more bleeding", "faster shrinkage", "Less extra water leaves fewer pores."),
        ("Concrete", "In M20 concrete, 20 stands for", "the characteristic compressive strength in N/mm² at 28 days", "the cement content", "the slump in mm", "the age in days", "It is measured on 150 mm cubes."),
        ("Concrete", "The slump test measures", "workability", "strength", "durability", "setting time", "It shows how easily fresh concrete flows."),
        ("Soil mechanics", "The Proctor test finds the", "optimum moisture content", "shear strength", "permeability", "liquid limit", "It gives the water content for the highest dry density."),
        ("Soil mechanics", "Effective stress equals total stress minus", "pore water pressure", "overburden pressure", "shear stress", "capillary rise", "This is Terzaghi's principle."),
        ("Surveying", "Contour lines that are close together show", "a steep slope", "flat ground", "a lake", "a valley line", "The height changes over a short distance."),
        ("Surveying", "An instrument that measures both angles and distances electronically is a", "total station", "dumpy level", "plane table", "prismatic compass", "It joins an electronic theodolite with distance measurement."),
        ("Structures", "A fixed beam has how many degrees of static indeterminacy for vertical loads?", "2", "1", "3", "0", "There are four reactions and two equations of equilibrium."),
        ("Transportation", "Raising the outer edge of a road on a curve is called", "superelevation", "camber", "gradient", "widening", "It balances the centrifugal force."),
        ("Environmental", "BOD measures", "oxygen needed by microorganisms to break down organic matter", "dissolved salts", "acidity", "suspended solids", "A high BOD means more organic pollution."),
    ],
}
TRACKS = list(TECHNICAL)


def _written(rng: random.Random, section: str, rows: list[tuple], count: int) -> list[tuple]:
    return [(section, topic, question, [right, *wrong], why) for topic, question, right, *wrong, why in rng.sample(rows, min(count, len(rows)))]


def _mixed(rng: random.Random, items: list[tuple]) -> list[dict]:
    questions = []
    for section, topic, question, options, why in items:
        order = rng.sample(range(4), 4)
        questions.append({
            "section": section, "topic": topic, "question": question, "options": [options[i] for i in order],
            "answer": order.index(0), "explanation": why,
        })
    return questions


def aptitude_test(seed: int) -> list[dict]:
    """15 questions: 6 quantitative, 5 reasoning and 4 verbal."""
    rng = random.Random(seed)
    quant = [(APTITUDE, *make(rng)) for make in rng.sample(QUANT, 6)]
    logic = [(REASONING, *make(rng)) for make in rng.sample(LOGIC, 2)] + _written(rng, REASONING, WRITTEN_LOGIC, 3)
    return _mixed(rng, quant + logic + _written(rng, VERBAL, WRITTEN_VERBAL, 4))


def technical_test(seed: int, track: str) -> list[dict]:
    """Up to 12 questions on the chosen branch, grouped by subject."""
    rng = random.Random(seed)
    rows = sorted(rng.sample(TECHNICAL[track], min(12, len(TECHNICAL[track]))))
    return _mixed(rng, [(topic, topic, question, [right, *wrong], why) for topic, question, right, *wrong, why in rows])
