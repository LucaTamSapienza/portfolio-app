// Everything the site says about Luca, in one place. Each line is a fact that can be checked at its link.
export const CONTACTS = [
  { label: "Email", text: "luca.tam04@gmail.com", url: "mailto:luca.tam04@gmail.com" },
  { label: "GitHub", text: "github.com/LucaTamSapienza", url: "https://github.com/LucaTamSapienza" },
  { label: "LinkedIn", text: "linkedin.com/in/luca-tam", url: "https://www.linkedin.com/in/luca-tam" },
  { label: "X", text: "x.com/LucaTam4", url: "https://x.com/LucaTam4" },
];
export interface Work {
  id: string;
  name: string;
  line: string;
  url: string;
}
/** In the order you meet them around the Colosseum. */
export const WORK: Work[] = [
  {
    id: "bench",
    name: "skill-scanner-bench",
    line: "I hid a few bad lines inside real agent skills. Then I checked who spots them.",
    url: "https://github.com/LucaTamSapienza/skill-scanner-bench",
  },
  {
    id: "injection",
    name: "injection-check",
    line: "Finds hidden instructions in files, before an AI reads them. Contracts, CVs, price quotes.",
    url: "https://github.com/LucaTamSapienza/injection-check",
  },
  {
    id: "glance",
    name: "glance",
    line: "Memory for agents, and a Markdown reader for people. Written in C.",
    url: "https://github.com/LucaTamSapienza/glance",
  },
  {
    id: "wrapped",
    name: "my-agents-wrapped",
    line: "Your year with coding agents, from the logs already on your computer.",
    url: "https://github.com/LucaTamSapienza/my-agents-wrapped",
  },
  {
    id: "adapter",
    name: "torch_adapter",
    line: "Google Summer of Code 2024. PyTorch code on OpenVINO, by changing one import.",
    url: "https://github.com/LucaTamSapienza/torch_adapter",
  },
  {
    id: "openvino",
    name: "OpenVINO",
    line: "11 pull requests in Intel's toolkit for running AI models faster. Open source.",
    url: "https://github.com/openvinotoolkit/openvino/pulls?q=is%3Apr+author%3ALucaTamSapienza+is%3Amerged",
  },
  {
    id: "faqbuddy",
    name: "FAQBuddy",
    line: "My thesis. Ask it about courses and professors, it looks up the answer.",
    url: "https://github.com/prollyyes/faqbuddy",
  },
  {
    id: "prisma",
    name: "PRISMA",
    line: "Every exam question, tested from three sides before the exam. Built in one day.",
    url: "https://github.com/LucaTamSapienza/ai-on-campus",
  },
];

/** The same day for whoever reads instead of riding: what each place says, in whole sentences. `[words](link)` is a link. */
export interface Stop {
  hour: string;
  place: string;
  lines: string[];
}
export const OPENING = "This site is a ride across Rome, on a scooter, with my cat in the backpack. Here is the same day in words.";
export const DAY: Stop[] = [
  {
    hour: "Dawn",
    place: "The edge of the city",
    lines: [
      "At 12 I built a gaming PC, on my own. It worked. Ten years later, same habit.",
      "In middle school I played the piano. Lulù, my cat, is better.",
      "My first scooter was a Peugeot Tweet 50. As fast as it sounds.",
    ],
  },
  {
    hour: "Afternoon",
    place: "San Lorenzo",
    lines: [
      "I studied Computer Engineering at Sapienza. At my first hackathon I came third, with people I had never met.",
      "Then Google Summer of Code 2024, with OpenVINO. I wrote a [PyTorch adapter](https://github.com/LucaTamSapienza/torch_adapter): you change one import.",
      "Third year, layoffs everywhere. My CVs went nowhere.",
      "I sold my car, a light blue Fiat Panda, and went back to two wheels.",
    ],
  },
  {
    hour: "Sunset",
    place: "The office",
    lines: [
      "I joined Martes AI in June 2025, when it wasn't even a company yet. We build AI agents for companies. Now Martes has an office. And a hoop.",
      "I build AI agents for work and measure what they really cost.",
    ],
  },
  {
    hour: "Dusk",
    place: "Minerva, at the university",
    lines: [
      "I worked on Minerva, the Italian language model, as an intern at Babelscape. My part was finding the sources.",
      "I trained and evaluated models on Leonardo, CINECA's supercomputer.",
      "Second place at BESTech Rome 2025, on agentic AI. And I'm still at Sapienza, for a master's in Computer Science and AI.",
    ],
  },
  { hour: "Night", place: "The Colosseum", lines: ["Eight arches are lit. One for each thing I made, or helped make."] },
];
export const GOODBYE = "That's my day. Come say hi.";

/** What Minerva can answer. No source, no answer. */
export interface Fact {
  title: string;
  text: string;
  source: string;
  url?: string;
  keys: string;
}
export const FACTS: Fact[] = [
  {
    title: "Who",
    text: "Luca Tam, 22, AI Engineer. Born in Rome.",
    source: "My GitHub page, first lines",
    url: "https://github.com/LucaTamSapienza",
    keys: "who are you name luca tam age old born rome live where from yourself introduce about",
  },
  {
    title: "Work",
    text: "I build AI agents for work and measure what they really cost.",
    source: "No public link for this one. Ask me, I'll show you.",
    url: "mailto:luca.tam04@gmail.com",
    keys: "what do you do work job agents ai engineer cost measure tokens daily profession",
  },
  {
    title: "Martes AI",
    text: "AI Engineer at Martes AI since June 2025. We build AI agents for companies. When I joined, it wasn't even a company yet.",
    source: "LinkedIn",
    url: "https://www.linkedin.com/in/luca-tam",
    keys: "martes company startup job work office joined since when employer currently",
  },
  {
    title: "Minerva",
    text: "I was an NLP Engineer Intern at Babelscape, October 2025 to July 2026. I worked on the retrieval behind Minerva, the Italian language model: finding the right sources.",
    source: "My GitHub page, under work: Babelscape",
    url: "https://github.com/LucaTamSapienza",
    keys: "minerva babelscape internship intern nlp retrieval rag sources italian llm language model search",
  },
  {
    title: "Leonardo",
    text: "I trained and evaluated models on Leonardo, CINECA's supercomputer.",
    source: "My GitHub page, under work: infrastructure",
    url: "https://github.com/LucaTamSapienza",
    keys: "leonardo cineca supercomputer hpc gpu training train models fine tuning distillation",
  },
  {
    title: "Google Summer of Code",
    text: "2024, with OpenVINO. I wrote a PyTorch adapter: you change one import.",
    source: "torch_adapter",
    url: "https://github.com/LucaTamSapienza/torch_adapter",
    keys: "google summer code gsoc openvino pytorch torch adapter import 2024 open source",
  },
  {
    title: "Open source",
    text: "11 merged pull requests in OpenVINO. If it's not open source, I'm only mildly interested.",
    source: "OpenVINO on GitHub",
    url: "https://github.com/openvinotoolkit/openvino/pulls?q=is%3Apr+author%3ALucaTamSapienza+is%3Amerged",
    keys: "open source openvino contribution contributions pull requests prs github merged",
  },
  {
    title: "Hackathons",
    text: "Third place at my first one, Hackathon24, with people I had never met. Second at BESTech Rome 2025, on agentic AI.",
    source: "LinkedIn",
    url: "https://www.linkedin.com/in/luca-tam",
    keys: "hackathon hackathons place won win prize competition bestech alten reply third second podium award",
  },
  {
    title: "skill-scanner-bench",
    text: "I hid a few bad lines inside real agent skills, then checked who notices. What decides is whether somebody reads them.",
    source: "GitHub",
    url: "https://github.com/LucaTamSapienza/skill-scanner-bench",
    keys: "built projects project skill scanner bench security malicious benchmark skills made portfolio",
  },
  {
    title: "injection-check",
    text: "A Claude Code plugin that finds hidden instructions in files, before a model reads them. Contracts, CVs, price quotes.",
    source: "GitHub",
    url: "https://github.com/LucaTamSapienza/injection-check",
    keys: "built projects project injection check prompt hidden text documents security plugin claude made",
  },
  {
    title: "glance",
    text: "A Markdown reader in C that doubles as memory for agents. It reads the same notes with a third fewer tokens.",
    source: "GitHub",
    url: "https://github.com/LucaTamSapienza/glance",
    keys: "built projects project glance markdown memory terminal c tokens notes reader made",
  },
  {
    title: "my-agents-wrapped",
    text: "Your year with coding agents, from the logs already on your computer.",
    source: "GitHub",
    url: "https://github.com/LucaTamSapienza/my-agents-wrapped",
    keys: "built projects project wrapped year agents logs tokens coding made",
  },
  {
    title: "PRISMA",
    text: "Three agents attack an exam question before the students see it. Built in one day, for a Reply case study.",
    source: "GitHub",
    url: "https://github.com/LucaTamSapienza/ai-on-campus",
    keys: "built projects project prisma exam teacher university reply campus multi agent one day made",
  },
  {
    title: "Thesis",
    text: "FAQBuddy: it answers questions about courses and professors, and it looks the answer up first.",
    source: "FAQBuddy on GitHub",
    url: "https://github.com/prollyyes/faqbuddy",
    keys: "thesis faqbuddy university degree bachelor rag sql questions students built",
  },
  {
    title: "Studies",
    text: "Computer Engineering at Sapienza, done. Now a master's in Computer Science and AI, same place.",
    source: "LinkedIn",
    url: "https://www.linkedin.com/in/luca-tam",
    keys: "study studies university sapienza degree master msc bachelor bsc education school student engineering",
  },
  {
    title: "The first PC",
    text: "At 12 I built a gaming PC, on my own.",
    source: "The garage, first stop on this ride",
    keys: "pc computer gaming first built child young twelve 12 start hobby games",
  },
  {
    title: "Lulù",
    text: "Lulù. Tabby, green eyes, a silver bell. She's in the backpack.",
    source: "Look behind you",
    keys: "cat lulu pet animal backpack bell tabby who is she",
  },
  {
    title: "The scooter",
    text: "A SYM Symphony 125. Before it a light blue Fiat Panda, and before that a Peugeot Tweet 50.",
    source: "You're sitting on it",
    keys: "scooter bike motorbike sym symphony panda car fiat peugeot tweet vehicle ride drive",
  },
  {
    title: "Contacts",
    text: "luca.tam04@gmail.com. I'm on GitHub, LinkedIn and X too.",
    source: "Email",
    url: "mailto:luca.tam04@gmail.com",
    keys: "contact reach email mail write talk hire linkedin github twitter x message touch how",
  },
];
/** What is printed on the book that comes down by itself, when nobody says anything. */
export const INVITE: Fact = {
  title: "Ask her",
  text: "Ask her about me. If there is a source, a book brings it down.",
  source: "No source, no answer.",
  keys: "",
};
export const ASK = ["What do you do?", "What did you do on Minerva?", "What have you built?", "Who's the cat?", "Are you the best?"];
