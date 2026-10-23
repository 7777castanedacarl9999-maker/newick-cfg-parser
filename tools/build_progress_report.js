const fs = require('fs');
const d = require('docx');
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  PageBreak, PageOrientation, LevelFormat, Footer, PageNumber,
} = d;

const FONT = 'Times New Roman';
const W = 9360;                 // usable width in DXA (Letter minus 1" margins)

const P = (text, opts = {}) => new Paragraph({
  spacing: { after: opts.after === undefined ? 160 : opts.after, line: opts.line || 276 },
  alignment: opts.align || AlignmentType.JUSTIFIED,
  indent: opts.indent,
  children: [new TextRun({ text, font: FONT, size: opts.size || 22, bold: opts.bold, italics: opts.italics, color: opts.color })],
});

const H = (text, level) => new Paragraph({
  heading: level,
  spacing: { before: 280, after: 140 },
  children: [new TextRun({ text, font: FONT, size: level === HeadingLevel.HEADING_1 ? 28 : 24, bold: true })],
});

const MONO = (text) => new Paragraph({
  spacing: { after: 40, line: 240 },
  indent: { left: 360 },
  children: [new TextRun({ text, font: 'Consolas', size: 18 })],
});

const PLACEHOLDER = (file) => new Paragraph({
  spacing: { before: 120, after: 120 },
  alignment: AlignmentType.CENTER,
  border: { top: { style: BorderStyle.DASHED, size: 6, color: '888888' }, bottom: { style: BorderStyle.DASHED, size: 6, color: '888888' }, left: { style: BorderStyle.DASHED, size: 6, color: '888888' }, right: { style: BorderStyle.DASHED, size: 6, color: '888888' } },
  children: [new TextRun({ text: `[ PASTE SCREENSHOT HERE — open ${file} in the editor and capture it ]`, font: FONT, size: 20, italics: true, color: '666666' })],
});

function table(rows, widths, opts = {}) {
  return new Table({
    width: { size: W, type: WidthType.DXA },
    columnWidths: widths,
    rows: rows.map((cells, r) => new TableRow({
      tableHeader: r === 0,
      children: cells.map((c, i) => new TableCell({
        width: { size: widths[i], type: WidthType.DXA },
        shading: r === 0 ? { type: ShadingType.CLEAR, fill: 'E8E8E8' } : undefined,
        margins: { top: 60, bottom: 60, left: 90, right: 90 },
        children: String(c).split('\n').map(line => new Paragraph({
          spacing: { after: 0, line: 240 },
          children: [new TextRun({ text: line, font: FONT, size: 19, bold: r === 0 || (opts.boldFirstCol && i === 0) })],
        })),
      })),
    })),
  });
}

// ---- figure explanations: the eight headings the memo requires -------------
function figure(n, title, file, info) {
  const out = [];
  out.push(new Paragraph({
    spacing: { before: 320, after: 120 },
    children: [new TextRun({ text: `Figure ${n}. ${title}`, font: FONT, size: 22, bold: true })],
  }));
  out.push(PLACEHOLDER(file));
  out.push(table([
    ['Required information', 'Explanation'],
    ['Functionality name', info.name],
    ['Purpose', info.purpose],
    ['Input used', info.input],
    ['Theory or algorithm applied', info.theory],
    ['Actual program behaviour', info.behaviour],
    ['Correctness verification', info.verify],
    ['Current limitations', info.limits],
    ['Implementation status', info.status],
  ], [2340, 7020], { boldFirstCol: true }));
  out.push(P('', { after: 0 }));
  return out;
}

const body = [];

// ============================ TITLE PAGE ===================================
body.push(
  new Paragraph({ spacing: { before: 1800, after: 0 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: 'UNIVERSITY OF NEGROS OCCIDENTAL–RECOLETOS', font: FONT, size: 24, bold: true })] }),
  new Paragraph({ spacing: { after: 700 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: 'College of Information Technology', font: FONT, size: 22 })] }),
  new Paragraph({ spacing: { after: 200 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: 'MIDTERM PROJECT PROGRESS CHECKING REPORT', font: FONT, size: 28, bold: true })] }),
  new Paragraph({ spacing: { after: 900 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: 'AutomataMemo04, SY 2026–2027', font: FONT, size: 22 })] }),
  new Paragraph({ spacing: { after: 700 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: 'Design and Development of a Context-Free Grammar-Based Parser for Newick-Format Phylogenetic Tree Validation and Comparison', font: FONT, size: 24, bold: true, italics: true })] }),
);
body.push(table([
  ['Course', 'Automata and Compiler Theories and Formal Languages (CSP20253X)'],
  ['Group', 'BSCS K31'],
  ['Members', 'Castañeda\nPineda\nRobles'],
  ['Programming language', 'Python 3.11 or later'],
  ['Instructor', 'Maxil S. Urocay, MSCS Candidate'],
  ['Date submitted', '[ FILL IN ]'],
  ['Repository', '[ FILL IN — the GitHub URL ]'],
], [2600, 6760], { boldFirstCol: true }));
body.push(new Paragraph({ children: [new PageBreak()] }));

// ====================== 1. PROJECT OVERVIEW ================================
body.push(H('1. Project Overview', HeadingLevel.HEADING_1));

body.push(H('1.1 Objectives', HeadingLevel.HEADING_2));
body.push(P('The project implements a system that decides whether a string in Newick format is a well-formed phylogenetic tree, using a context-free grammar and a pushdown automaton written directly from their formal definitions. Around that recogniser the system implements the formal-language pipeline the course requires: grammar simplification, conversion to Chomsky and Greibach normal forms, pushdown automaton construction and simulation, deterministic finite automaton minimisation, and a demonstration that the language is not regular.'));
body.push(P('The specific objective for the Midterm term is a working implementation of the context-free and pushdown stages, with every claim about the system supported by a test whose expected result was written from the specification before the program ran.'));

body.push(H('1.2 Note on project type', HeadingLevel.HEADING_2));
body.push(P('The project does not appear in the list of project types in Section 2 of AutomataMemo04. Following the instruction to document the features applicable to the assigned project, the evidence below is organised around this project’s own features. Two of the memo’s listed project types do correspond to components of this system, and both are documented: DFA minimisation using partition refinement and table filling (Figure 13), and the Myhill–Nerode characterisation (Figure 14). A pumping-lemma demonstration is also included (Figure 15).'));

body.push(H('1.3 Scope', HeadingLevel.HEADING_2));
body.push(P('The system accepts a bounded subset of the Newick format over the alphabet of letters, digits, and the characters ( ) , : ; . _ and -. It supports rooted trees in which every leaf carries a label, optional labels on internal nodes, optional unsigned decimal branch lengths, polytomies of any arity, and nesting to the measured stack limit.'));

body.push(H('1.4 Limitations', HeadingLevel.HEADING_2));
body.push(P('Quoted labels, bracketed comments and scientific notation are outside the supported subset and are rejected by the lexical analyser. Branch lengths are unsigned, so a negative length is rejected. Visualisation is textual; graphical state diagrams are not implemented. The Greibach conversion is bounded by a production budget, for the reason given in Figure 11. The agreement-subtree comparison engine is a Final-term requirement and is not implemented.'));
body.push(new Paragraph({ children: [new PageBreak()] }));

// ====================== 2. CURRENT PROGRAM DESIGN ==========================
body.push(H('2. Current Program Design', HeadingLevel.HEADING_1));

body.push(H('2.1 Program flow', HeadingLevel.HEADING_2));
body.push(P('The system is a pipeline. Each stage consumes the output of the stage before it, and the token stream is the interface that holds the stages apart.'));
[
  'Newick string',
  '      |',
  '      v',
  '[ Lexical analyser ]  -- rejects characters outside the alphabet',
  '      |  token stream',
  '      v',
  '[ Parser ] <---- [ Grammar ] <---- grammar file',
  '      |              |',
  '      |              +--> [ Simplify ] --> [ CNF ] --> [ GNF ]',
  '      |              |',
  '      |              +--> [ CFG to PDA ] --> [ PDA simulator ]',
  '      v',
  '[ Parse tree ] --> [ Derivations ]',
  '      |',
  '      v',
  'Accept, or a structured error report',
].forEach(l => body.push(MONO(l)));

body.push(H('2.2 The grammar', HeadingLevel.HEADING_2));
body.push(P('The grammar is G = (V, T, P, S) with start symbol Tree. Terminals are written in lower case because an upper-case initial marks a variable.'));
[
  'Tree      -> Branch ;',
  'Branch    -> Subtree Length',
  'Subtree   -> Internal | Leaf',
  'Internal  -> ( BranchSet ) OptName',
  'Leaf      -> name',
  'BranchSet -> Branch | Branch , BranchSet',
  'OptName   -> name | eps',
  'Length    -> : number | eps',
].forEach(l => body.push(MONO(l)));
body.push(P('Two properties of this grammar matter to the implementation. It is unambiguous because BranchSet is right-recursive; the alternative formulation is ambiguous and is demonstrated in Figure 8. It is not LL(1) as written, because both alternatives of BranchSet begin with Branch, so the parser uses the left-factored pair BranchSet -> Branch BranchSetTail and BranchSetTail -> , BranchSet | eps.', { after: 200 }));

body.push(H('2.3 Algorithm outline: recursive-descent parsing', HeadingLevel.HEADING_2));
[
  'function Tree():',
  '    node <- Branch()',
  '    expect(SEMI)',
  '    if any token remains: error "trailing input"',
  '    return node',
  '',
  'function BranchSet():            # left-factored',
  '    nodes <- [ Branch() ]',
  '    nodes.extend(BranchSetTail())',
  '    return nodes',
  '',
  'function BranchSetTail():',
  '    if next token is COMMA:',
  '        consume it',
  '        return BranchSet()',
  '    return []                    # the epsilon alternative',
].forEach(l => body.push(MONO(l)));
body.push(P('Every variable of the grammar is one function, so the parser can be read as a transcription of the specification. Each function returns the subtree it recognised, so the parse tree is built during recognition rather than in a second pass.', { after: 200 }));

body.push(H('2.4 Algorithm outline: grammar simplification', HeadingLevel.HEADING_2));
[
  '1. Epsilon-elimination',
  '     nullable <- least fixed point of',
  '         { A : A -> eps } U { A : A -> X1..Xk, all Xi nullable }',
  '     rewrite each production over every subset of its nullable symbols',
  '',
  '2. Unit-production elimination        (after 1: step 1 creates unit rules)',
  '     unitPairs(A) <- reflexive transitive closure of A -> B',
  '     copy every non-unit production of each reachable B into A',
  '',
  '3. Useless-symbol elimination         (two passes, in this order)',
  '     a. remove non-generating symbols',
  '     b. remove unreachable symbols',
].forEach(l => body.push(MONO(l)));
body.push(P('The order is forced by the algorithms. Step 1 can leave a right-hand side holding a single variable, so it must precede step 2. Within step 3, a symbol can become unreachable only once a non-generating symbol has been removed, so pass (a) must precede pass (b); the reverse order leaves a grammar that is not fully reduced.', { after: 200 }));
body.push(new Paragraph({ children: [new PageBreak()] }));

// ====================== 3. IMPLEMENTATION EVIDENCE =========================
body.push(H('3. Implementation Evidence', HeadingLevel.HEADING_1));
body.push(P('Every figure below is produced by running the program. To regenerate all of them on the machine being reported, run:'));
body.push(MONO('python tools/make_report_evidence.py'));
body.push(P('That writes one text file per figure into results/figures/, together with the environment record and the timing table. Open each file in the editor and screenshot it.', { after: 200 }));

const figs = [
  [1, 'The grammar loaded and displayed as G = (V, T, P, S)', 'results/figures/fig01-grammar.txt', {
    name: 'Context-free grammar representation and display',
    input: 'data/grammars/newick.txt',
    purpose: 'Loads a grammar from a file into the four-tuple G = (V, T, P, S) and prints it. Every later stage, including simplification, both normal forms and the pushdown automaton construction, operates on this structure.',
    theory: 'Context-free grammar as a four-tuple. Productions are held as a mapping from each variable to its list of right-hand sides, because every later stage repeatedly looks up a variable’s alternatives and none needs the productions in file order.',
    behaviour: 'The loader reads one production per line, splits alternatives on the vertical bar, classifies each symbol as a variable or a terminal by its initial letter, takes the start symbol from the first line, and converts the reserved token eps to the empty right-hand side. It then recomputes V and T from the productions and prints the four-tuple.',
    verify: 'The printed variable set, terminal set, start symbol and productions are compared with the specification in Chapter III, section 3.3. All eight productions and all seven terminals appear, and the start symbol is Tree.',
    limits: 'The loader rejects a grammar in which a variable is used but never defined. A variable that has productions but generates nothing is accepted here and removed later by the useless-symbol stage; the distinction is a group decision recorded in the project decision log.',
    status: 'Fully functional and tested. Eight catalogued grammar-loading tests pass.',
  }],
  [2, 'A valid tree accepted, with its parse tree and measurements', 'results/figures/fig02-validate-accept.txt', {
    name: 'Syntax analysis of a well-formed input',
    input: 'data/trees/valid/TREE-V10.nwk, containing ((A:1.5,B:2.5)Node1:0.5,C:3.0)Root;',
    purpose: 'Decides whether an input belongs to the language of the grammar, and on acceptance reports the parse tree together with the measurements used in the performance analysis.',
    theory: 'Recursive-descent parsing over the left-factored grammar. One function per grammar variable, with the parse tree constructed during the same traversal that performs the recognition.',
    behaviour: 'The lexical analyser produces 20 tokens. The parser applies 31 productions, reaching a maximum recursion depth of 14, and returns a tree of 5 nodes, 3 leaves and height 3. The input exercises every optional part of the grammar at once: an internal node that carries both a name and a branch length, and a named root.',
    verify: 'The parse tree is compared with the structure derived by hand from the grammar: Node1 groups A and B, and C is its sibling under Root. The tree is then written back out in Newick form and reparsed; the result is identical, which confirms no structure was lost.',
    limits: 'The reported depth is the depth of the recursion, not of the tree; the two differ because several functions are entered per tree level.',
    status: 'Fully functional and tested. All 15 valid and boundary trees are accepted.',
  }],
  [3, 'An invalid tree rejected by the parser, with a structured error', 'results/figures/fig03-validate-reject.txt', {
    name: 'Structured syntax-error reporting',
    input: 'data/trees/invalid/TREE-I13.nwk, containing (A:-1,B);',
    purpose: 'Reports a syntax error with enough information to identify the rule that was violated, rather than reporting only that the input is malformed.',
    theory: 'An error is raised where the token required by a production is not the token present. The report names the production, which is what allows a failure to be attributed to a specific rule of the specification.',
    behaviour: 'The lexical analyser reads the hyphen as part of a name, so -1 becomes a NAME token rather than a NUMBER. The parser reaches the Length production, requires a NUMBER and finds a NAME, and reports: position 3, found NAME ‘-1’, expected NUMBER, production Length -> : number.',
    verify: 'The grammar defines number as unsigned, so a negative branch length is outside the language. The reported production is the one that constrains branch lengths, and the reported position is the first character of the offending token.',
    limits: 'The parser reports the first error and stops; it does not recover and continue in order to report further errors in the same input.',
    status: 'Fully functional and tested. All 30 invalid trees are rejected, each by the expected stage.',
  }],
  [4, 'An input rejected by the lexical analyser rather than the parser', 'results/figures/fig04-lexical-reject.txt', {
    name: 'Lexical error reporting, and the separation of the two stages',
    input: 'data/trees/invalid/TREE-I28.nwk, containing A@;',
    purpose: 'Demonstrates that an input containing a character outside the alphabet is rejected before the parser is reached, and that the two kinds of failure are reported differently.',
    theory: 'Lexical analysis over the supported alphabet. A character outside the alphabet produces no token, so no production is yet under consideration and no production can be named in the report.',
    behaviour: 'The scanner reads the name A, then meets the at sign, which is not in the alphabet, and reports a lexical error at position 1 naming the offending character. The parser is never invoked.',
    verify: 'Compared with Figure 3, which fails in the parser and names a production. Five of the thirty invalid trees fail at this stage: a label containing a space, a hash symbol, an at sign, a quoted label and a bracketed comment. The remaining twenty-five fail in the parser.',
    limits: 'The lexical report names the character and its position but not a production, because at that stage none applies.',
    status: 'Fully functional and tested.',
  }],
  [5, 'The parse tree in four renderings, with measurements', 'results/figures/fig05-parse-tree.txt', {
    name: 'Parse-tree construction and display',
    input: 'data/trees/valid/TREE-V10.nwk',
    purpose: 'Displays the parse tree as structure, as a derivation tree labelled by the production applied at each node, and written back out in Newick form, together with the quantities reported in the performance analysis.',
    theory: 'A parse tree records the productions applied in deriving a string. The derivation-tree rendering labels each node with its production, which shows the parser as an expression of the grammar.',
    behaviour: 'The indented rendering shows Root containing Node1 and leaf C, with A and B under Node1. The derivation rendering labels each internal node Internal -> ( BranchSet ) OptName and each leaf Leaf -> name, with Length -> : number where a branch length is present.',
    verify: 'The round-trip check at the end of the figure reparses the regenerated Newick string and compares the leaf sequence with the original. The figure reports an identical parse.',
    limits: 'The rendering is textual. Graphical tree drawing is not implemented.',
    status: 'Fully functional and tested.',
  }],
  [6, 'Leftmost derivation of an accepted string', 'results/figures/fig06-leftmost.txt', {
    name: 'Leftmost derivation',
    input: 'data/trees/valid/TREE-V03.nwk, containing (A:0.1,B:0.2);',
    purpose: 'Produces the sequence of sentential forms leading from the start variable to the input, expanding the leftmost variable at each step.',
    theory: 'A derivation is a sequence of sentential forms in which one variable is replaced at each step by the right-hand side of one of its productions. In a leftmost derivation the variable replaced is always the leftmost one.',
    behaviour: 'The derivation runs for 16 steps, beginning Tree, then Branch ;, then Subtree Length ;, and ending at the token sequence ( name : number , name : number ) ;. Each line names the production applied.',
    verify: 'The derivation is read off the parse tree rather than searched for, so the productions reported are those the parser actually applied. The final sentential form is compared with the token stream the lexical analyser produced for the same input.',
    limits: 'The derivation is shown over token classes, so the output reads name and number rather than A and 0.1.',
    status: 'Fully functional and tested.',
  }],
  [7, 'Rightmost derivation of the same string', 'results/figures/fig07-rightmost.txt', {
    name: 'Rightmost derivation',
    input: 'data/trees/valid/TREE-V03.nwk, the same input as Figure 6',
    purpose: 'Produces the derivation of the same string expanding the rightmost variable at each step, for comparison with Figure 6.',
    theory: 'The same definition as the leftmost derivation, with the rightmost variable replaced at each step. For an unambiguous grammar both derivations correspond to the same parse tree.',
    behaviour: 'The derivation also runs for 16 steps but in a different order: Length -> eps is applied at step 3 rather than step 16, because the rightmost variable is expanded first. The final sentential form is identical to that of Figure 6.',
    verify: 'The two derivations are compared directly. Both begin at Tree and end at the same token sequence, and both apply the same multiset of productions in different orders, which is what the grammar being unambiguous predicts.',
    limits: 'As for Figure 6, the derivation is shown over token classes.',
    status: 'Fully functional and tested.',
  }],
  [8, 'Grammar ambiguity, demonstrated and removed', 'results/figures/fig08-ambiguity.txt', {
    name: 'Ambiguity analysis of the polytomy production',
    input: 'A node with three children, under each of the two formulations of BranchSet',
    purpose: 'Exhibits two distinct parse trees for one string under the ambiguous formulation, and shows that the right-recursive formulation admits only one.',
    theory: 'A grammar is ambiguous when some string in its language has two distinct parse trees. Ambiguity is undecidable for context-free grammars in general, so the demonstration is on a specific string rather than a decision about the grammar.',
    behaviour: 'Under BranchSet -> Branch | BranchSet , BranchSet the figure prints two parse trees of 13 nodes each for the list b1 , b2 , b3, differing in whether the first two children or the last two are grouped first. Under BranchSet -> Branch | Branch , BranchSet it prints one tree of 11 nodes. The figure also reports the number of parses for lists of one to seven children: 1, 1, 2, 5, 14, 42, 132.',
    verify: 'Both printed trees yield the same string, which is the definition of ambiguity. The counts are the Catalan numbers, which is the known number of ways to parenthesise a list, so the enumeration can be checked against a closed form rather than only inspected.',
    limits: 'The demonstration applies to the polytomy production. It is not a general ambiguity test, and no such test exists.',
    status: 'Fully functional and tested.',
  }],
  [9, 'Grammar simplification, reported after each stage', 'results/figures/fig09-simplify.txt', {
    name: 'Epsilon, unit and useless-symbol elimination',
    input: 'data/grammars/newick.txt, the project grammar',
    purpose: 'Removes the three classes of production that complicate the normal-form conversions, reporting the grammar and its size after each stage so the effect of each is visible separately.',
    theory: 'The three stages and the order they must run in, as set out in section 2.4 above.',
    behaviour: 'The project grammar begins with 12 productions. Epsilon-elimination leaves 12, having removed the two epsilon productions and added the rewritten alternatives. Unit elimination raises the count to 18, because each chain is replaced by the productions it reached. Useless-symbol elimination reduces it to 15, removing Leaf and Internal, which became unreachable once they had been inlined.',
    verify: 'The nullable set is computed as OptName and Length, which matches the two productions in the grammar that derive the empty string. The intermediate increase at the unit stage is expected and is explained by the algorithm. On the demonstration grammars the results are checked against hand-worked answers: GRAM-U02, which contains the cycle A -> B and B -> A, terminates and reduces to S -> b.',
    limits: 'Unit elimination increases the number of productions before the final stage reduces it. On a dense grammar this intermediate growth can be large.',
    status: 'Fully functional and tested. Eleven catalogued grammar tests cover the three stages.',
  }],
  [10, 'Conversion to Chomsky Normal Form, with independent verification', 'results/figures/fig10-cnf.txt', {
    name: 'Chomsky Normal Form conversion and form checking',
    input: 'data/grammars/newick.txt',
    purpose: 'Converts a simplified grammar so that every production has either exactly two variables or exactly one terminal on its right-hand side, and verifies that the result satisfies those conditions.',
    theory: 'Conversion in two steps: replace each terminal occurring in a right-hand side of length two or more by a new variable introduced for it, then break every right-hand side longer than two symbols into a chain of two-symbol productions.',
    behaviour: 'The 12 productions of the project grammar become 31 in Chomsky Normal Form. New variables of the form T_( and T_name are introduced for the isolated terminals, and chain variables for the longer right-hand sides. The figure ends with the line reporting that the form was verified.',
    verify: 'The verifier is written independently of the converter and examines every production of the result against the defining conditions, so an error in the conversion is detected rather than assumed absent. It is itself exercised by two catalogued tests: GRAM-F01, a grammar in the form, and GRAM-F02, one that is not.',
    limits: 'The conversion requires a simplified grammar, since the form admits neither epsilon nor unit productions. Simplification is therefore run first, automatically.',
    status: 'Fully functional and tested. Verified on all 23 loadable grammars in the test set.',
  }],
  [11, 'Conversion to Greibach Normal Form, with its documented limit', 'results/figures/fig11-gnf.txt', {
    name: 'Greibach Normal Form conversion and form checking',
    input: 'data/grammars/newick.txt',
    purpose: 'Converts a grammar so that every production begins with a terminal followed by zero or more variables, and verifies the result.',
    theory: 'Conversion from Chomsky Normal Form: order the variables; substitute forward so that no production of a variable begins with an earlier variable; remove the immediate left recursion that substitution exposes, which substitution alone cannot remove; then substitute backwards so that every production begins with a terminal.',
    behaviour: 'The project grammar converts to 111 productions in Greibach Normal Form, and the form is verified. On the two large generated grammars the conversion is abandoned: it exceeds a budget of 20,000 productions and raises an error naming the stage and the size reached.',
    verify: 'As for Figure 10, the verifier is independent of the converter and is exercised by GRAM-F03 and GRAM-F04. Verified on 21 of the 23 loadable grammars; the remaining two are the large grammars described below.',
    limits: 'This is the significant limitation in the system and it is a property of the algorithm, not a defect in this implementation. Greibach conversion substitutes each variable’s right-hand sides into every production beginning with it, repeatedly, so the intermediate grammar can grow exponentially. Rather than exhaust memory, the implementation stops at a stated budget and reports where it stopped. Simplification and Chomsky conversion handle the same grammars in milliseconds: GRAM-L02 goes from 150 productions to 3,007 after simplification and 5,390 in Chomsky Normal Form, in 41 milliseconds.',
    status: 'Fully functional on grammars within the budget, and the limit is reported rather than concealed.',
  }],
  [12, 'Pushdown automaton constructed from the grammar and simulated', 'results/figures/fig12-pda.txt', {
    name: 'Grammar-to-automaton construction, stack simulation, and both acceptance conditions',
    input: 'The project grammar, simulated on data/trees/valid/TREE-V02.nwk, containing (A,B);',
    purpose: 'Constructs a pushdown automaton from the grammar and simulates it, displaying each step as an instantaneous description and demonstrating acceptance by empty stack and by final state.',
    theory: 'The standard one-state construction: a transition for each production that replaces a variable on the stack with the right-hand side, and a transition for each terminal that matches it against the input. The automaton simulates a leftmost derivation, with the stack holding the unexpanded part of the sentential form.',
    behaviour: 'The constructed automaton has one state, 19 transitions and the start variable Tree as its initial stack symbol. On the input it explores 51 configurations, reaches a maximum stack depth of 8, and accepts. The figure then shows the same input accepted by final state, after the standard conversion that introduces a bottom marker and an accepting state.',
    verify: 'The automaton is compared with the parser on 42 catalogued tree cases. Both acceptance conditions agree with the parser and with the expected results in the manifest on every one.',
    limits: 'The construction yields a non-deterministic automaton whatever the grammar, because a variable with more than one production gives more than one move on the same configuration. The figure reports this as NPDA. The simulator therefore searches configurations breadth-first, which is why a short input explores 51 of them. This is a property of the construction, not of the grammar: the same grammar is parsed deterministically by recursive descent once left-factored.',
    status: 'Fully functional and tested.',
  }],
  [13, 'DFA minimisation by partition refinement and table filling', 'results/figures/fig13-dfa-min.txt', {
    name: 'Deterministic finite automaton minimisation and distinguishability analysis',
    input: 'The token automaton for an unsigned decimal number, built with a redundant state so that minimisation has something to merge',
    purpose: 'Minimises a deterministic finite automaton, reports the successive partitions, and gives for each distinguishable pair of states a shortest string that tells them apart.',
    theory: 'Partition refinement begins with accepting and non-accepting states separated and repeatedly splits any block whose members move to different blocks on some symbol. Table filling marks pairs of states as distinguishable, starting from pairs where exactly one is accepting, and propagating.',
    behaviour: 'The automaton has five states. Refinement proceeds in three steps and ends with four blocks, merging frac and frac2. The distinguishability table reports a shortest witness for each distinguishable pair, for example frac from int by ‘.0’ and point from start by ‘0.0’.',
    verify: 'The two algorithms are run on the same automaton and must agree; they do. Every witness is checked by running both states on it and confirming that exactly one accepts. All witnesses pass this check.',
    limits: 'The automata minimised are the token automata of the lexical analyser, which is where a deterministic finite automaton appears in this project. The number automaton is deliberately built with a redundant state so that the refinement has an effect to show.',
    status: 'Fully functional and tested.',
  }],
  [14, 'The Myhill–Nerode correspondence, checked rather than asserted', 'results/figures/fig14-nerode.txt', {
    name: 'Myhill–Nerode equivalence classes and their correspondence with the minimal automaton',
    input: 'The minimal number automaton, with sample strings up to length three over { 0, 1, . }',
    purpose: 'Groups strings into equivalence classes and confirms that the classes correspond exactly to the states of the minimal automaton.',
    theory: 'Two strings are indistinguishable with respect to a language when no extension tells them apart. The theorem states that a language is regular exactly when this relation has finitely many classes, and that the minimal automaton has one state per class.',
    behaviour: 'The figure groups the sample strings by the state each reaches, then compares, for all 780 pairs of sample strings, whether they reach the same state with whether any sample extension distinguishes them. The two agree on every pair, with no disagreements. The four live classes correspond to the four states of the minimal automaton, with one further class for the strings that leave the automaton.',
    verify: 'The check is the verification: the correspondence is tested on every pair rather than stated. The figure also records the other direction of the theorem for the Newick language, where the prefixes consisting of one, two, three and more opening parentheses are pairwise distinguishable, so the relation has infinitely many classes and the language is not regular.',
    limits: 'The correspondence is checked on sample strings up to a bounded length, not on all strings. It is a check of the implementation against the theorem, not a proof of the theorem.',
    status: 'Fully functional and tested.',
  }],
  [15, 'The pumping-lemma argument for non-regularity', 'results/figures/fig15-pumping.txt', {
    name: 'Demonstration that the Newick language is not regular',
    input: 'The witness string consisting of p opening parentheses, a name, and p closing parentheses, for p = 3',
    purpose: 'Shows that the Newick language fails the pumping lemma for regular languages, which is the justification for modelling it with a context-free grammar rather than a finite automaton.',
    theory: 'The pumping lemma states that for every regular language there is a length p such that every string in the language of length at least p can be written x y z with |xy| <= p, |y| >= 1, and x y^i z in the language for every i. To show a language is not regular it suffices to exhibit, for an arbitrary p, one string that admits no such decomposition.',
    behaviour: 'For p = 3 the figure enumerates all six decompositions the lemma permits, pumps each to i = 2, and runs the parser on each result. None is in the language. The figure repeats this for p from one to six, reporting zero survivors in every case.',
    verify: 'Each pumped string is tested by the parser, so the rejection is established by the implementation rather than assumed. The figure then gives the structural reason, which is what makes the argument general rather than a finite check.',
    limits: 'This is the point the memo requires to be stated explicitly. Enumerating decompositions for particular values of p does not by itself constitute a proof, because the lemma quantifies over every p. The proof is the structural argument, which the figure states: since |xy| <= p and the first p characters are all opening parentheses, y is a non-empty run of opening parentheses, so pumping adds opening parentheses without adding closing ones and the result is unbalanced for every p. The enumeration is a demonstration that the reasoning is correctly implemented, not a substitute for it.',
    status: 'Fully functional and tested.',
  }],
];

figs.forEach(([n, title, file, info]) => figure(n, title, file, info).forEach(x => body.push(x)));
body.push(new Paragraph({ children: [new PageBreak()] }));

// ====================== 4. IMPORTANT CODE SECTIONS =========================
body.push(H('4. Important Code Sections', HeadingLevel.HEADING_1));
body.push(P('Four extracts, chosen because each carries a decision that affects correctness.'));

body.push(H('4.1 Nullable variables, as a least fixed point (src/simplify.py)', HeadingLevel.HEADING_2));
[
  'def nullable_variables(grammar):',
  '    nullable = set()',
  '    changed = True',
  '    while changed:',
  '        changed = False',
  '        for variable, rhss in grammar.productions.items():',
  '            if variable in nullable:',
  '                continue',
  '            for rhs in rhss:',
  '                if all(symbol in nullable for symbol in rhs):',
  '                    nullable.add(variable)',
  '                    changed = True',
  '                    break',
  '    return nullable',
].forEach(l => body.push(MONO(l)));
body.push(P('The loop repeats until no further variable is added. The condition covers the base case without a separate test: a production with an empty right-hand side satisfies all() vacuously, so a variable deriving the empty string is admitted on the first pass.', { after: 200 }));

body.push(H('4.2 The left-factored BranchSet (src/parser.py)', HeadingLevel.HEADING_2));
[
  'def branch_set(self):',
  '    """BranchSet -> Branch BranchSetTail"""',
  '    nodes = [self.branch()]',
  '    nodes.extend(self.branch_set_tail())',
  '    return nodes',
  '',
  'def branch_set_tail(self):',
  '    """BranchSetTail -> , BranchSet | eps"""',
  '    if self._at(COMMA):',
  '        self.index += 1',
  '        return self.branch_set()',
  '    return []',
].forEach(l => body.push(MONO(l)));
body.push(P('The published grammar has both alternatives of BranchSet beginning with Branch, which one token of lookahead cannot separate. Left-factoring was preferred to an iterative loop over commas because it keeps one function per production, which is the property that lets the parser be read as the specification.', { after: 200 }));

body.push(H('4.3 Validating before normalising (src/grammar.py)', HeadingLevel.HEADING_2));
[
  'for alternative in rhs_text.split("|"):',
  '    symbols = alternative.split()',
  '',
  '    if not symbols:',
  '        raise GrammarError(f"line {line_number}: empty alternative")',
  '',
  '    if EPSILON_TOKEN in symbols:',
  '        alternatives.append(EPSILON)       # convert AFTER the check',
  '    else:',
  '        alternatives.append(tuple(symbols))',
].forEach(l => body.push(MONO(l)));
body.push(P('An empty alternative and a genuine epsilon production both become the empty tuple once converted, so after conversion they cannot be told apart. The information that distinguishes them exists only before it. Filtering out blank alternatives would silently accept the malformed grammar that test GRAM-I03 exists to reject.', { after: 200 }));

body.push(H('4.4 Parsing input deeper than the Python stack (src/parser.py)', HeadingLevel.HEADING_2));
[
  'needed = 8 * len(tokens) + 1000',
  'if needed <= sys.getrecursionlimit():',
  '    return _parse_tokens(tokens)',
  'return _parse_on_deep_stack(tokens, needed)',
].forEach(l => body.push(MONO(l)));
body.push(P('A caterpillar tree of n leaves nests n-1 deep, and a polytomy of n children recurses n times through BranchSet, so both exceed the default limit of 1,000 frames at around a thousand leaves. Deep inputs are parsed on a worker thread with a larger stack rather than by rewriting BranchSet as a loop, which would break the correspondence between productions and functions. The depth actually reached is recorded and reported as a measurement.', { after: 200 }));
body.push(new Paragraph({ children: [new PageBreak()] }));

// ====================== 5. TESTING AND RESULTS =============================
body.push(H('5. Testing and Results', HeadingLevel.HEADING_1));

body.push(H('5.1 Method', HeadingLevel.HEADING_2));
body.push(P('The test set holds 112 catalogued items in data/manifest.csv, one row per file recording its identifier, path, category, the property it tests, its expected result and its source. Every expected result is derived from the specification before the program is executed. An expected result is never revised because the program disagreed with it: either the program is corrected, or the reason the specification was wrong is recorded in the decision log. The test runner reads the manifest rather than holding expected results in code, so a change that alters behaviour appears as a disagreement with the specification.'));
body.push(MONO('python -m tests.run_tests'));
body.push(P('The full run is Figure 16, and the complete fourteen-field record for all 112 tests is in results/figures/test-record-full.csv.', { after: 160 }));
body.push(...figure(16, 'The full test suite', 'results/figures/fig16-test-suite.txt', {
  name: 'Catalogued regression suite',
  input: 'All 112 rows of data/manifest.csv',
  purpose: 'Runs every catalogued test and compares the actual result with the expected result recorded in the manifest.',
  theory: 'Regression testing against a specification rather than against previous output.',
  behaviour: 'The run reports 112 passed, 0 failed, 0 skipped.',
  verify: 'A passing suite establishes that the program agrees with the manifest. It does not establish that the manifest is correct; the expected results were written from the specification by hand, and several were checked by hand-derivation.',
  limits: 'The suite tests the catalogued cases only. Two to three real-world Newick samples required by the dataset requirements are not yet collected.',
  status: 'Fully functional.',
}));

body.push(H('5.2 Representative test cases', HeadingLevel.HEADING_2));
body.push(table([
  ['Test case', 'Input or scenario', 'Expected result', 'Actual result', 'Status'],
  ['TREE-V01', 'A;  (a single named leaf)', 'Accept', 'Accept', 'Pass'],
  ['TREE-V04', '(A,B,C);  (a three-way polytomy)', 'Accept', 'Accept', 'Pass'],
  ['TREE-V08', '(A:0.1,B:0.2)Root:0.0;  (name and length on the root)', 'Accept', 'Accept', 'Pass'],
  ['TREE-B02', '(A);  (a single child)', 'Accept', 'Accept', 'Pass'],
  ['TREE-B03', 'A leaf nested 50 levels deep', 'Accept', 'Accept', 'Pass'],
  ['TREE-B05', 'A node with 20 children', 'Accept', 'Accept', 'Pass'],
  ['TREE-I01', '(A,B  (missing a closing parenthesis)', 'Reject', 'Reject, parser', 'Pass'],
  ['TREE-I13', '(A:-1,B);  (a negative branch length)', 'Reject', 'Reject, parser', 'Pass'],
  ['TREE-I20', '();  (an empty branch)', 'Reject', 'Reject, parser', 'Pass'],
  ['TREE-I26', 'A B;  (a space inside a label)', 'Reject', 'Reject, lexical', 'Pass'],
  ['TREE-I30', '(A[comment],B);  (a bracketed comment)', 'Reject', 'Reject, lexical', 'Pass'],
  ['GRAM-I03', 'S -> a |  (an empty alternative)', 'Reject', 'Reject', 'Pass'],
  ['GRAM-I04', 'S -> A  (A is never defined)', 'Reject', 'Reject', 'Pass'],
  ['GRAM-S02', 'S -> A, A -> A a  (A generates nothing)', 'Accept, then reduce', 'Accepted, reduced to empty', 'Pass'],
  ['GRAM-U02', 'A -> B, B -> A  (a unit cycle)', 'Accept, then reduce', 'Accepted, reduced to S -> b', 'Pass'],
  ['GRAM-F02', 'S -> A B C  (not in Chomsky Normal Form)', 'Reject', 'Reject', 'Pass'],
  ['GRAM-F04', 'S -> A a  (not in Greibach Normal Form)', 'Reject', 'Reject', 'Pass'],
], [1300, 3300, 1700, 1960, 1100]));

body.push(H('5.3 Language preservation across the transformations', HeadingLevel.HEADING_2));
body.push(P('The original grammar, its simplified form, its Chomsky Normal Form and its Greibach Normal Form must accept the same language. This was checked by enumerating every string of token classes up to length eight and confirming that all four agree on acceptance or rejection, using the CYK recogniser as a common decision procedure so that the four are compared by the same mechanism.'));
body.push(table([
  ['Maximum length', 'Strings tested', 'Accepted by all four', 'Disagreements', 'Elapsed'],
  ['4', '2,801', '3', '0', '0.1 s'],
  ['5', '19,608', '4', '0', '0.7 s'],
  ['6', '137,257', '8', '0', '6.5 s'],
  ['7', '960,800', '13', '0', '62.7 s'],
  ['8', '6,725,601', '26', '0', '594.1 s'],
], [1900, 1900, 2260, 1700, 1600]));
body.push(P('', { after: 60 }));
body.push(P('This is the second point the memo requires to be stated explicitly. Agreement on a finite collection of strings is supporting evidence; it does not establish equivalence for all strings. The check can reveal a transformation that changes the language, by exhibiting a string on which two forms disagree. It cannot establish that no transformation does so, because agreement up to length eight says nothing about longer strings. A complete equivalence-checking procedure for context-free grammars does not exist: equivalence of context-free grammars is undecidable. What is reported here is sample testing, and it is reported as such.'));
body.push(P('The bound of eight was chosen because it is the shortest length at which every production of the grammar participates in at least one derivation. A tree consisting of an internal node with two children, a name and a branch length requires exactly eight tokens, and a shorter bound would leave the recursive alternative of BranchSet together with the non-empty alternatives of OptName and Length jointly unexercised.', { after: 200 }));

body.push(H('5.4 Performance', HeadingLevel.HEADING_2));
body.push(P('Each measurement is taken over ten trials and the median reported, the median being preferred to the mean because a single trial delayed by other activity on the machine distorts the mean and does not distort the median. The hardware and software are recorded in results/figures/environment.txt and must be filled in for the machine used.'));
body.push(...figure(17, 'Parsing performance over fifteen generated trees', 'results/figures/fig17-performance.txt', {
  name: 'Timing and structural measurement across input sizes and shapes',
  input: 'Fifteen generated trees: five sizes from 10 to 10,000 leaves, in balanced, caterpillar and polytomy shapes',
  purpose: 'Measures how parsing time and the structural quantities grow with input size and with tree shape.',
  theory: 'Recursive descent visits each token a constant number of times, so time is expected to grow close to linearly with input length, independently of shape.',
  behaviour: 'Timing grows close to linearly with the number of tokens in all three shapes. The shapes differ sharply in the structural measurements rather than in time: at 10,000 leaves the balanced tree has height 15, the caterpillar 10,000, and the polytomy 2.',
  verify: 'The measured growth is compared with the expectation of linear growth. The maximum recursion depth tracks tree height as predicted, which is what makes the caterpillar the shape that exercises the deep-stack handling of section 4.4.',
  limits: 'Timings on a sample of inputs do not establish an asymptotic bound. No claim of a complexity bound is made on the strength of these measurements; the complexity analysis is a Final-term requirement.',
  status: 'Fully functional.',
}));
body.push(new Paragraph({ children: [new PageBreak()] }));

// ====================== 6. PROGRESS SUMMARY ================================
body.push(H('6. Progress Summary', HeadingLevel.HEADING_1));
body.push(table([
  ['No.', 'Required feature or component', 'Current status', 'Evidence and remaining work'],
  ['1', 'Input definition and validation\n(alphabet, token classes, grammar file loading)', 'Fully functional', 'Figures 1, 2, 3 and 4. All 15 valid and boundary trees accepted, all 30 invalid trees rejected by the expected stage, all 8 grammar-loading tests pass.'],
  ['2', 'Core algorithm implementation\n(parser, simplification, CNF, GNF, pushdown automaton)', 'Fully functional, one documented limit', 'Figures 2, 9, 10, 11 and 12. Greibach conversion exceeds its production budget on the two large generated grammars; the limit is a property of the algorithm and is reported, not concealed.'],
  ['3', 'Intermediate processing display\n(derivations, stack traces, grammar after each stage)', 'Fully functional', 'Figures 5, 6, 7, 9 and 12. Both derivations, the parse tree in four renderings, the grammar after each simplification stage, and every instantaneous description of the automaton.'],
  ['4', 'Final output and interpretation\n(accept, reject, structured error report)', 'Fully functional', 'Figures 2, 3 and 4. Errors report position, token found, tokens expected and the production violated; lexical and syntactic failures are reported distinctly.'],
  ['5', 'Testing and correctness verification', 'Fully functional', 'Figure 16 and section 5. 112 of 112 catalogued tests pass; expected results written from the specification before running; full fourteen-field record exported.'],
  ['6', 'Project-specific requirements\n(DFA minimisation, Myhill–Nerode, pumping lemma, ambiguity analysis)', 'Fully functional', 'Figures 8, 13, 14 and 15. Both minimisation algorithms agree; all distinguishability witnesses verified; 780 Myhill–Nerode pairs checked with no disagreements.'],
  ['7', 'Preliminary-term modules\n(NFA, subset construction, regular expressions)', 'Not yet in the repository', 'The lexical analyser is implemented and tested. The separate NFA, subset-construction and regular-expression modules required by the Preliminary term are not present and must be added and corrected.'],
  ['8', 'Visualisation', 'Partially functional', 'Textual rendering of parse trees, transition tables and automaton traces is implemented. Graphical state diagrams are not.'],
], [600, 2560, 1800, 4400]));

body.push(H('6.1 Overall functional progress', HeadingLevel.HEADING_2));
body.push(P('The project guidelines list 31 features. Counting only features that are implemented and tested, as the memo requires:'));
body.push(table([
  ['Classification', 'Count', 'Items'],
  ['Implemented and tested', '27', 'DFA minimisation; distinguishability; Myhill–Nerode; pumping lemma; CFG representation; leftmost and rightmost derivations; parse-tree generator; ambiguity analysis; epsilon, unit and useless-symbol elimination; complete simplification; CNF; GNF; PDA definition; stack simulator; acceptance by final state; acceptance by empty stack; the DPDA or NPDA determination; CFG-to-PDA conversion; parser; structured error reporting; CYK recogniser; integrated pipeline; tests; README and run guide; version-control history.'],
  ['Partially implemented', '1', 'Visualisation: textual output complete, graphical state diagrams not implemented.'],
  ['Not yet implemented', '1', 'Preliminary-term corrections: the NFA, subset-construction and regular-expression modules.'],
  ['Pending instructor clarification', '2', 'Closure properties, and whether a minimum test count applies.'],
], [2200, 900, 6260]));
body.push(P('', { after: 80 }));
body.push(P('Counting the 29 features whose scope is settled, 27 are implemented and tested and one is partially implemented, giving 27.5 of 29, or approximately 95 per cent. Counting all 31 listed features, including the two awaiting clarification, gives 27.5 of 31, or approximately 89 per cent.'));
body.push(P('The figure reported is 89 per cent, the more conservative of the two. It counts only features that have been implemented and tested, treats the partially implemented visualisation as half, and counts the two features awaiting clarification against the total rather than excluding them.', { bold: false }));
body.push(P('The percentage should be confirmed by the group before submission, since it depends on how the Preliminary-term modules and the two unclarified items are scoped.', { italics: true }));
body.push(new Paragraph({ children: [new PageBreak()] }));

// ====================== 7. REMAINING TASKS =================================
body.push(H('7. Remaining Tasks', HeadingLevel.HEADING_1));
body.push(table([
  ['Task', 'Why it is outstanding', 'Responsible', 'Planned completion'],
  ['Add the Preliminary-term NFA, subset-construction and regular-expression modules to the repository, and confirm they run from a clean copy', 'Required by the Midterm guidelines as corrected Preliminary work. The lexical analyser exists; these separate modules do not.', '[ FILL IN ]', '[ FILL IN ]'],
  ['Collect two to three real-world Newick samples', 'The dataset requirements ask for them, with a checked licence and an APA citation. The directory data/trees/real/ is empty.', '[ FILL IN ]', '[ FILL IN ]'],
  ['Derive expected results for the twelve comparison pairs by hand', 'They must be written from the specification before the comparison engine runs. Chapter I fixes trees as rooted, so rooted agreement is the correct reading.', '[ FILL IN ]', '[ FILL IN ]'],
  ['Ask the instructor whether closure properties are required, and whether a minimum test count applies', 'Both affect the scope and the completion percentage reported above.', '[ FILL IN ]', '[ FILL IN ]'],
  ['Graphical state diagrams', 'Textual rendering is implemented; graphical output is not. Console output is acceptable under the memo, so this is an enhancement rather than a gap.', '[ FILL IN ]', '[ FILL IN ]'],
  ['Agreement-subtree comparison engine, Turing machine or RAM analysis, and complexity analysis', 'Final-term requirements, outside the Midterm scope.', '[ FILL IN ]', 'Final term'],
], [3000, 3200, 1500, 1660]));

body.push(H('7.1 Issues encountered and resolved', HeadingLevel.HEADING_2));
body.push(P('Three defects were found by the test set and are recorded here because each changed the implementation.'));
body.push(table([
  ['Issue', 'Resolution'],
  ['Parsing a tree of 1,000 leaves or more raised a recursion error. A caterpillar of n leaves nests n-1 deep and a polytomy of n children recurses n times, both beyond the default limit of 1,000 frames.', 'Deep inputs are parsed on a worker thread with a larger stack, rather than rewriting BranchSet as a loop, which would have broken the correspondence between productions and parser functions. The depth reached is recorded as a measurement.'],
  ['Table filling reported incorrect distinguishing witnesses. It treated a missing transition as distinguishing on its own, which is wrong: reaching a dead state is not the same as rejecting immediately, because the other state may also be non-accepting yet still reach an accepting state later.', 'The automaton is completed with an explicit dead state before the ordinary rule is applied, and propagation is breadth-first so that the first witness recorded for a pair is a shortest one. Every witness is now checked by running both states on it.'],
  ['Three call sites drove the parser directly rather than through the entry point that handles deep input, so they failed on large trees even though the parser itself did not.', 'All of them now go through a single function that returns both the tree and the parser that built it, and takes the same deep-stack path.'],
], [4680, 4680]));
body.push(new Paragraph({ children: [new PageBreak()] }));

// ====================== 8. REFERENCES ======================================
body.push(H('8. References', HeadingLevel.HEADING_1));
[
  'Aho, A. V., Lam, M. S., Sethi, R., & Ullman, J. D. (2007). Compilers: Principles, techniques, and tools (2nd ed.). Pearson Addison-Wesley.',
  'Bar-Hillel, Y., Perles, M., & Shamir, E. (1961). On formal properties of simple phrase structure grammars. Zeitschrift für Phonetik, Sprachwissenschaft und Kommunikationsforschung, 14(2), 143–172.',
  'Chomsky, N. (1959). On certain formal properties of grammars. Information and Control, 2(2), 137–167.',
  'Felsenstein, J. (2004). Inferring phylogenies. Sinauer Associates.',
  'Greibach, S. A. (1965). A new normal-form theorem for context-free phrase structure grammars. Journal of the ACM, 12(1), 42–52.',
  'Hopcroft, J. E. (1971). An n log n algorithm for minimizing states in a finite automaton. In Z. Kohavi & A. Paz (Eds.), Theory of machines and computations (pp. 189–196). Academic Press.',
  'Hopcroft, J. E., Motwani, R., & Ullman, J. D. (2007). Introduction to automata theory, languages, and computation (3rd ed.). Pearson Addison-Wesley.',
  'Rabin, M. O., & Scott, D. (1959). Finite automata and their decision problems. IBM Journal of Research and Development, 3(2), 114–125.',
  'Sipser, M. (2013). Introduction to the theory of computation (3rd ed.). Cengage Learning.',
  'Thompson, K. (1968). Programming techniques: Regular expression search algorithm. Communications of the ACM, 11(6), 419–422.',
].forEach(r => body.push(new Paragraph({
  spacing: { after: 140, line: 276 },
  indent: { left: 720, hanging: 720 },
  alignment: AlignmentType.JUSTIFIED,
  children: [new TextRun({ text: r, font: FONT, size: 22 })],
})));
body.push(P('The reference list above covers the sources cited in this report. Chavan and Jadhav (2023), cited in the project documentation for grammar simplification, should be added with its full details before submission.', { italics: true }));

// ============================= BUILD =======================================
const doc = new Document({
  styles: { default: { document: { run: { font: FONT, size: 22 } } } },
  sections: [{
    properties: {
      page: {
        size: { width: 12240, height: 15840 },
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
      },
    },
    footers: {
      default: new Footer({ children: [new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })],
      })] }),
    },
    children: body,
  }],
});

Packer.toBuffer(doc).then(b => {
  fs.writeFileSync('/home/claude/newick-cfg-parser/results/Midterm-Progress-Report-BSCS-K31.docx', b);
  console.log('written:', b.length, 'bytes');
});
