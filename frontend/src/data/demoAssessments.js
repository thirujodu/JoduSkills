export const demoAssessmentsByTopic = {
  'variables-and-values': {
    title: 'Variables and values: knowledge check',
    passingPercentage: 80,
    questions: [
      {
        id: 'variable-purpose',
        questionText: 'Which statement best describes a variable in Python?',
        marks: 1,
        options: [
          { id: 'name-refers-value', text: 'A name that refers to a value' },
          { id: 'always-print', text: 'A command that always prints text' },
          { id: 'program-file', text: 'A file that stores every program' },
          { id: 'python-keyword', text: 'A keyword required at the start of every line' },
        ],
        correctOptionId: 'name-refers-value',
        explanation: 'A variable name lets a program refer to a value and use it in later expressions.',
      },
      {
        id: 'assignment-operator',
        questionText: 'Which operator assigns a value to a variable?',
        marks: 1,
        options: [
          { id: 'equals', text: '=' },
          { id: 'double-equals', text: '==' },
          { id: 'not-equals', text: '!=' },
          { id: 'arrow', text: '->' },
        ],
        correctOptionId: 'equals',
        explanation: 'A single equals sign assigns a value. A double equals sign compares two values.',
      },
      {
        id: 'reassignment-output',
        questionText: 'What does this code display?',
        codeSnippet: 'count = 2\ncount = count + 3\nprint(count)',
        marks: 1,
        options: [
          { id: 'two', text: '2' },
          { id: 'three', text: '3' },
          { id: 'five', text: '5' },
          { id: 'error', text: 'An error because count cannot change' },
        ],
        correctOptionId: 'five',
        explanation: 'The second assignment reads 2, adds 3, and stores the result 5 in count.',
      },
      {
        id: 'valid-name',
        questionText: 'Which is a valid Python variable name?',
        marks: 1,
        options: [
          { id: 'lesson-count', text: 'lesson_count' },
          { id: 'lesson-count-hyphen', text: 'lesson-count' },
          { id: '2-lessons', text: '2_lessons' },
          { id: 'class-keyword', text: 'class' },
        ],
        correctOptionId: 'lesson-count',
        explanation: 'A variable name can contain letters, digits, and underscores, but cannot start with a digit or use a reserved keyword.',
      },
      {
        id: 'assignment-vs-comparison',
        questionText: 'What does the expression points == 10 do?',
        marks: 1,
        options: [
          { id: 'compares', text: 'Checks whether points is equal to 10' },
          { id: 'assigns', text: 'Assigns 10 to points' },
          { id: 'increments', text: 'Adds 10 to points' },
          { id: 'deletes', text: 'Removes the points variable' },
        ],
        correctOptionId: 'compares',
        explanation: 'The == operator compares two values and evaluates to True or False; it does not assign a value.',
      },
    ],
  },
  'welcome-to-python': createAssessment('Welcome to Python: knowledge check', [
    createQuestion('welcome-print-output', 'What does print("Hello, learner!") display?', [
      ['hello', 'Hello, learner!'],
      ['print-call', 'print("Hello, learner!")'],
      ['nothing', 'Nothing; print only stores text'],
      ['error', 'A syntax error because text needs square brackets'],
    ], 'hello', 'print() sends the supplied string to the output.'),
    createQuestion('welcome-case-sensitive', 'Which is the correctly capitalized Python built-in function?', [
      ['print-lower', 'print()'],
      ['Print-upper', 'Print()'],
      ['PRINT-caps', 'PRINT()'],
      ['display', 'display()'],
    ], 'print-lower', 'Python names are case-sensitive, and the built-in function is spelled print in lowercase.'),
    createQuestion('welcome-string-quotes', 'Which expression is a valid string literal?', [
      ['matched-double', '"Ready to learn"'],
      ['missing-end', '"Ready to learn'],
      ['mismatched', '"Ready to learn\''],
      ['bare-text', 'Ready to learn'],
    ], 'matched-double', 'A string must begin and end with matching quotation marks.'),
    createQuestion('welcome-program', 'What is a computer program?', [
      ['instructions', 'A set of instructions a computer can execute'],
      ['monitor', 'A physical display connected to a computer'],
      ['network', 'A collection of unrelated files'],
      ['keyboard', 'A device used only to enter numbers'],
    ], 'instructions', 'A program is a sequence of instructions that a computer can carry out.'),
    createQuestion('welcome-print-argument', 'In print("Start"), what is "Start"?', [
      ['argument', 'The value passed to the print() function'],
      ['keyword', 'A Python keyword that declares a class'],
      ['variable', 'A variable created automatically by print()'],
      ['operator', 'An arithmetic operator'],
    ], 'argument', 'The string is an argument supplied to the print() function.'),
  ]),
  'first-python-program': createAssessment('Your first Python program: knowledge check', [
    createQuestion('first-order', 'In a simple script without control-flow statements, how are lines normally executed?', [
      ['top-down', 'From the first statement to the last'],
      ['bottom-up', 'From the last statement to the first'],
      ['random', 'In a random order on each run'],
      ['alphabetical', 'In alphabetical order by variable name'],
    ], 'top-down', 'Python normally executes statements from top to bottom.'),
    createQuestion('first-assignment', 'Which line assigns the text "Build" to the name task?', [
      ['assignment', 'task = "Build"'],
      ['comparison', 'task == "Build"'],
      ['function', 'task("Build")'],
      ['comment', '# task "Build"'],
    ], 'assignment', 'A single equals sign assigns a value to a name.'),
    createQuestion('first-output', 'What does this program display?', [
      ['output-build', 'Build'],
      ['output-task', 'task'],
      ['output-error', 'An error because task is text'],
      ['output-none', 'Nothing'],
    ], 'output-build', 'The first statement assigns the string to task, and the next prints its value.', 'task = "Build"\nprint(task)'),
    createQuestion('first-statement', 'Which line is a function call that displays a message?', [
      ['call', 'print("Welcome")'],
      ['assignment', 'message = "Welcome"'],
      ['comment', '# Welcome'],
      ['string', '"Welcome"'],
    ], 'call', 'Calling print() asks Python to display the supplied message.'),
    createQuestion('first-variable', 'Why might a program store a message in a variable before printing it?', [
      ['reuse', 'So the value has a readable name and can be reused'],
      ['required', 'Python requires every string to be assigned first'],
      ['faster', 'Variables always make a program run faster'],
      ['convert', 'The variable automatically converts text to a number'],
    ], 'reuse', 'A descriptive variable name makes values easier to reuse and understand.'),
  ]),
  'working-with-strings': createAssessment('Working with strings: knowledge check', [
    createQuestion('strings-text', 'What kind of information does a Python string represent?', [
      ['text', 'Text characters'],
      ['whole-number', 'Only whole numbers'],
      ['condition', 'A true-or-false condition only'],
      ['function', 'A reusable function body'],
    ], 'text', 'Strings represent text, including letters, punctuation, and spaces.'),
    createQuestion('strings-fstring', 'Which expression inserts the value of name into a greeting?', [
      ['fstring', 'f"Hello, {name}"'],
      ['literal-braces', '"Hello, name"'],
      ['list', '["Hello", name]'],
      ['comment', '# Hello, {name}'],
    ], 'fstring', 'An f-string evaluates the expression inside braces when the string is created.'),
    createQuestion('strings-concatenate', 'What does "Py" + "thon" produce?', [
      ['python', 'Python'],
      ['space', 'Py thon'],
      ['list', 'A list containing two strings'],
      ['error', 'A type error'],
    ], 'python', 'The + operator joins two strings directly without adding a space.'),
    createQuestion('strings-length', 'What value does len("code") return?', [
      ['four', '4'],
      ['three', '3'],
      ['zero', '0'],
      ['error', 'A string has no length'],
    ], 'four', 'The string contains four characters, so len() returns 4.'),
    createQuestion('strings-quotes', 'Which pair of quotes is valid for one string literal?', [
      ['single-pair', '\'hello\''],
      ['mixed-pair', '\'hello"'],
      ['opening-only', '"hello'],
      ['no-quotes', 'hello'],
    ], 'single-pair', 'A string literal must use a matching opening and closing quote.'),
  ]),
  'numbers-and-operators': createAssessment('Numbers and operators: knowledge check', [
    createQuestion('numbers-multiply', 'What is the result of 6 * 4?', [
      ['24', '24'],
      ['10', '10'],
      ['2', '2'],
      ['64', '64'],
    ], '24', 'The * operator multiplies its operands: 6 times 4 is 24.'),
    createQuestion('numbers-division', 'What type of result does 7 / 2 produce in Python?', [
      ['float', 'A floating-point result: 3.5'],
      ['integer', 'An integer result: 3'],
      ['string', 'The string "7/2"'],
      ['boolean', 'True'],
    ], 'float', 'The / operator performs true division and returns a floating-point result.'),
    createQuestion('numbers-floor-division', 'What is the result of 7 // 2?', [
      ['three', '3'],
      ['three-half', '3.5'],
      ['four', '4'],
      ['zero', '0'],
    ], 'three', 'Floor division discards the fractional part for these positive operands.'),
    createQuestion('numbers-remainder', 'What does 10 % 3 evaluate to?', [
      ['one', '1'],
      ['three', '3'],
      ['zero', '0'],
      ['thirty', '30'],
    ], 'one', 'The modulo operator returns the remainder after division; 10 divided by 3 leaves 1.'),
    createQuestion('numbers-exponent', 'Which operator raises a number to a power in Python?', [
      ['power', '**'],
      ['multiply', '*'],
      ['floor-divide', '//'],
      ['modulo', '%'],
    ], 'power', 'The ** operator performs exponentiation, such as 2 ** 3 for 8.'),
  ]),
  'decisions-with-if': createAssessment('Make decisions with if: knowledge check', [
    createQuestion('if-keyword', 'Which keyword begins a conditional block in Python?', [
      ['if', 'if'],
      ['when', 'when'],
      ['check', 'check'],
      ['switch', 'switch'],
    ], 'if', 'The if keyword introduces a condition whose truth determines whether its block runs.'),
    createQuestion('if-colon', 'What punctuation ends an if condition line?', [
      ['colon', 'A colon (:)'],
      ['semicolon', 'A semicolon (;)'],
      ['comma', 'A comma (,)'],
      ['period', 'A period (.)'],
    ], 'colon', 'A colon marks the start of the indented block controlled by the condition.'),
    createQuestion('if-equality', 'Which operator checks whether two values are equal?', [
      ['equals', '=='],
      ['assign', '='],
      ['not-equal', '!='],
      ['greater', '>'],
    ], 'equals', 'The == operator compares two values and evaluates to True or False.'),
    createQuestion('if-indentation', 'How does Python identify the body of an if statement?', [
      ['indentation', 'By the indented lines below the condition'],
      ['braces', 'By curly braces around the body'],
      ['parentheses', 'By parentheses around every body line'],
      ['keyword-end', 'By an end keyword after the body'],
    ], 'indentation', 'Indentation defines the body of an if statement in Python.'),
    createQuestion('if-elif', 'What is elif commonly used for?', [
      ['additional-condition', 'Checking another condition when the preceding if or elif was false'],
      ['loop-exit', 'Stopping a loop immediately'],
      ['function-return', 'Returning a value from a function'],
      ['variable-create', 'Creating a new variable'],
    ], 'additional-condition', 'elif adds another conditional branch to an if/elif/else decision.'),
  ]),
  'loops': createAssessment('Repeat work with loops: knowledge check', [
    createQuestion('loops-for', 'What does a for loop commonly do?', [
      ['iterate', 'Runs its body for each item in an iterable'],
      ['define', 'Defines a function'],
      ['compare', 'Compares two values for equality'],
      ['import', 'Loads a module automatically'],
    ], 'iterate', 'A for loop visits values from an iterable and runs its indented body for each one.'),
    createQuestion('loops-range', 'Which values are produced by range(3)?', [
      ['zero-to-two', '0, 1, and 2'],
      ['one-to-three', '1, 2, and 3'],
      ['zero-to-three', '0, 1, 2, and 3'],
      ['three-only', '3'],
    ], 'zero-to-two', 'range(3) starts at zero and stops before three.'),
    createQuestion('loops-body', 'Where must the body of a Python for loop appear?', [
      ['indented', 'On indented lines below the for statement'],
      ['same-line-only', 'Only on the same line after a comma'],
      ['before-loop', 'Before the for statement'],
      ['braces', 'Inside curly braces'],
    ], 'indented', 'Python uses indentation to group statements in a loop body.'),
    createQuestion('loops-break', 'What does break do inside a loop?', [
      ['exit-loop', 'Ends the nearest enclosing loop'],
      ['skip-current', 'Skips only the current iteration'],
      ['restart-loop', 'Restarts the loop from its first item'],
      ['return-none', 'Returns None from the current function'],
    ], 'exit-loop', 'break immediately exits the nearest enclosing loop.'),
    createQuestion('loops-continue', 'What does continue do inside a loop?', [
      ['next-iteration', 'Skips to the next iteration'],
      ['exit-loop', 'Ends the whole loop'],
      ['stop-program', 'Stops the entire Python program'],
      ['define-function', 'Defines a function'],
    ], 'next-iteration', 'continue skips the remaining body for this iteration and proceeds to the next one.'),
  ]),
  'functions': createAssessment('Functions that do a job: knowledge check', [
    createQuestion('functions-def', 'Which keyword defines a function in Python?', [
      ['def', 'def'],
      ['func', 'func'],
      ['function', 'function'],
      ['make', 'make'],
    ], 'def', 'Python function definitions begin with the def keyword.'),
    createQuestion('functions-call', 'If greet is a function, how do you call it with the name "Mina"?', [
      ['call', 'greet("Mina")'],
      ['definition', 'def greet("Mina")'],
      ['assignment', 'greet = "Mina"'],
      ['comment', '# greet("Mina")'],
    ], 'call', 'A function call uses its name followed by parentheses containing the argument.'),
    createQuestion('functions-return', 'What does return do inside a function?', [
      ['send-result', 'Ends the function call and sends a value back to its caller'],
      ['display-value', 'Always prints the value to the terminal'],
      ['repeat-body', 'Runs the function body again'],
      ['create-parameter', 'Creates a new parameter automatically'],
    ], 'send-result', 'return ends the current function call and optionally supplies a result.'),
    createQuestion('functions-parameter', 'In def greet(name):, what is name?', [
      ['parameter', 'A parameter that receives a value when the function is called'],
      ['argument', 'The call that runs the function'],
      ['keyword', 'A Python keyword that ends a function'],
      ['return-value', 'The value automatically printed by the function'],
    ], 'parameter', 'A parameter is a named input in the function definition.'),
    createQuestion('functions-none', 'What does a function return if it reaches its end without a return statement?', [
      ['none', 'None'],
      ['zero', '0'],
      ['false', 'False'],
      ['empty-string', 'An empty string'],
    ], 'none', 'Python functions return None when they finish without an explicit return value.'),
  ]),
  'collections': createAssessment('Lists and dictionaries: knowledge check', [
    createQuestion('collections-list', 'Which collection keeps items in an ordered sequence?', [
      ['list', 'A list'],
      ['dictionary', 'A dictionary'],
      ['function', 'A function'],
      ['condition', 'An if condition'],
    ], 'list', 'A list stores an ordered sequence of items.'),
    createQuestion('collections-index', 'What is the index of the first item in a Python list?', [
      ['zero', '0'],
      ['one', '1'],
      ['minus-one', '-1'],
      ['length', 'The list length'],
    ], 'zero', 'Python sequences use zero-based indexing, so the first item is at index 0.'),
    createQuestion('collections-append', 'Which method adds an item to the end of a list named topics?', [
      ['append', 'topics.append("loops")'],
      ['add', 'topics.add("loops")'],
      ['insert-end', 'topics.end("loops")'],
      ['push', 'topics.push("loops")'],
    ], 'append', 'The list append() method adds one item to the end of a list.'),
    createQuestion('collections-dictionary', 'How do you read the value associated with the "name" key in course?', [
      ['key-lookup', 'course["name"]'],
      ['attribute', 'course.name'],
      ['index', 'course[0]'],
      ['call', 'course("name")'],
    ], 'key-lookup', 'Dictionary values are accessed by placing their key in square brackets.'),
    createQuestion('collections-missing-key', 'What exception can occur when code reads a dictionary key that does not exist?', [
      ['key-error', 'KeyError'],
      ['index-error', 'IndexError'],
      ['name-error', 'NameError'],
      ['syntax-error', 'SyntaxError'],
    ], 'key-error', 'A dictionary lookup for a missing key raises KeyError.'),
  ]),
}

function createAssessment(title, questions) {
  return { title, passingPercentage: 80, questions }
}

function createQuestion(id, questionText, choices, correctOptionId, explanation, codeSnippet) {
  return {
    id,
    questionText,
    marks: 1,
    options: choices.map(([optionId, text]) => ({ id: optionId, text })),
    correctOptionId,
    explanation,
    ...(codeSnippet ? { codeSnippet } : {}),
  }
}
