/** Which subjects each branch studies in Semesters I to VI at SGBAU. Only names, so the public website stays small. */
export const UNIVERSITY = "Sant Gadge Baba Amravati University";
const FIRST = ["Applied Mathematics I", "Engineering Physics", "Computer Programming", "Engineering Mechanics"];
const SECOND = ["Applied Mathematics II", "Engineering Chemistry", "Basic Electrical Engineering", "Engineering Graphics"];
const DISCRETE = "Discrete Structure and Graph Theory", NETWORK = "Data Communication and Networking", DATABASE = "Database Management Systems";
const [DATA, OS, AUTOMATA, CLOUD, ALGORITHM, PYTHON] = ["Data Structures", "Operating System", "Theory of Computation", "Cloud Computing", "Design and Analysis of Algorithm", "Programming Methodology using Python"];
const ARCHITECTURE = "Computer Architecture and Organization", STATISTICS = "Probability and Statistics for Data Science";
const SECURITY = ["Security Policy and Governance", "Artificial Intelligence"]; // The published syllabus prints both under one code.

/** Semesters III to VI of each branch, and its own first-year subject. */
const PLAN = {
  "Computer Science and Engineering": ["Computer Fundamentals", [DISCRETE, "Object Oriented Programming", DATA], [NETWORK, OS, AUTOMATA], [DATABASE, "Compiler Design", ARCHITECTURE], [...SECURITY, ALGORITHM, CLOUD]],
  "Computer Engineering": ["Computer Fundamentals", [DISCRETE, PYTHON, DATA], [NETWORK, OS, AUTOMATA], [DATABASE, "Compiler Design", ARCHITECTURE], [...SECURITY, ALGORITHM, CLOUD]],
  "CSE (Data Science)": ["Computer Fundamentals", [DISCRETE, PYTHON, DATA], [NETWORK, OS, STATISTICS], [DATABASE, "Compiler Design", ARCHITECTURE], [...SECURITY, ALGORITHM, CLOUD]],
  "Artificial Intelligence and Data Science": ["Computer Fundamentals", [DISCRETE, "Object Oriented Programming", DATA], [NETWORK, OS, STATISTICS], [DATABASE, "Machine Learning Techniques", "Data Science"], ["Data Analytics", ALGORITHM, CLOUD]],
  "Information Technology": ["Computer Fundamentals", [DISCRETE, "Object Oriented Programming", "Analog and Digital Electronics"], [DATA, "Data Communication and Networking (IT)", "Computer Organization and Architecture (IT)"], ["Database Management Systems (IT)", "Operating Systems (IT)", AUTOMATA], ["Compiler Design", ALGORITHM, "Artificial Intelligence (IT)"]],
  "Electronics and Telecommunication": ["Introduction to Digital Electronics", ["Electronic Devices and Circuits", "Electro Magnetic Waves", "Signals and Systems"], ["Analog and Digital Communications", "Analog Circuits", "Network Theory"], ["Microcontroller", "Digital Signal Processing", "Communication Network"], ["Digital Image Processing", "Embedded Systems", "UHF and Microwave Engineering"]],
  "Electrical Engineering": ["Generation of Electrical Energy", ["Electronics Components and Circuits", "Electrical Circuit Analysis", "Electrical Measurements and Instrumentation"], ["Electrical Machines I", "Control System", "Electromagnetic Fields"], ["Power Electronics", "Electrical Machines II", "Power System I"]],
  "Mechanical Engineering": ["Elements of Mechanical Engineering", ["Engineering Thermodynamics", "Manufacturing Technology", "Mechanics of Materials"], ["Material Science", "Fluid Mechanics", "Energy Conversion I"], ["Heat Transfer", "Theory of Machines", "Measurement Systems"], ["Design of Machine Elements", "Metrology and Quality Control", "Hydraulic Machines"]],
  "Civil Engineering": ["Fundamentals of Civil Engineering", ["Strength of Materials", "Concrete Technology", "Building Construction and Materials"], ["Surveying", "Transportation Engineering", "Building Planning and Designing"], ["Environmental Engineering", "Geotechnical Engineering", "Design of Reinforced Concrete Structure"], ["Structural Analysis", "Fluid Mechanics (Civil)", "Design of Steel Structure"]],
};

/** [{ branch, semesters: [[subject names], ...] }] */
export const SEMESTERS = Object.entries(PLAN).map(([branch, [own, ...later]]) => ({ branch, semesters: [FIRST, [...SECOND, own], ...later] }));
