"""Module #27: Scope and Namespaces. 3 topics, authored and subprocess-verified."""

MODULE = {'slug': 'python-scope-and-namespaces',
 'title': 'Scope and Namespaces',
 'description': 'Understand how Python resolves names across local, enclosing, global, and built-in scope.',
 'number': 27,
 'tier': 'INTERMEDIATE',
 'topics': {'local-global-nonlocal-scope': {'title': 'Local, Global, and Nonlocal Scope',
                                            'introduction': 'Every name in Python belongs to a scope that '
                                                            'determines where it can be read or changed. '
                                                            'This lesson distinguishes local, global, and '
                                                            'nonlocal scope, and shows how a nested function '
                                                            'can close over a variable from its enclosing '
                                                            'function.',
                                            'definition': 'Scope is the region of a program where a name is '
                                                          'visible and can be looked up; Python resolves a '
                                                          'name using the Local, Enclosing, Global, Built-in '
                                                          '(LEGB) order.',
                                            'objectives': ['Distinguish local, global, and built-in scope '
                                                           'when a name is looked up.',
                                                           'Use the global keyword to modify a module-level '
                                                           'variable from inside a function.',
                                                           'Use the nonlocal keyword to modify an enclosing '
                                                           "function's variable from a nested function.",
                                                           'Explain how a closure keeps access to variables '
                                                           'from its enclosing scope after that scope has '
                                                           'returned.'],
                                            'syntax': 'global name inside a function declares that an '
                                                      'assignment refers to the module-level variable, not a '
                                                      'new local one. nonlocal name inside a nested function '
                                                      'refers to a variable in the nearest enclosing '
                                                      'function scope, not global and not local.',
                                            'real_world': 'Configuration counters, caches, and small '
                                                          'stateful helpers are often implemented with '
                                                          'closures and nonlocal variables instead of a full '
                                                          'class, keeping related state and behavior '
                                                          'together in one function.',
                                            'common_mistake': 'Assigning to a name inside a function without '
                                                              'global or nonlocal creates a new local '
                                                              'variable instead of modifying the outer one, '
                                                              'which silently breaks code that expected to '
                                                              'update the existing variable.',
                                            'best_practices': 'Prefer passing values as arguments and '
                                                              'returning results over relying on global '
                                                              'state; reserve global/nonlocal for small, '
                                                              'clearly documented cases such as a counter or '
                                                              'an accumulator inside a closure.',
                                            'note': 'Python decides whether a name is local to a function at '
                                                    'compile time, based on whether that name is assigned '
                                                    'anywhere in the function body, which is why a bare read '
                                                    'before an unguarded local assignment can raise '
                                                    'UnboundLocalError.',
                                            'summary': 'Python looks up a name using Local, Enclosing, '
                                                       'Global, then Built-in scope. Use global to modify a '
                                                       'module-level variable and nonlocal to modify an '
                                                       "enclosing function's variable from a nested "
                                                       'function.',
                                            'examples': [('Read versus modify a global variable',
                                                          'counter = 0\n'
                                                          '\n'
                                                          'def increment():\n'
                                                          '    global counter\n'
                                                          '    counter += 1\n'
                                                          '\n'
                                                          'increment()\n'
                                                          'increment()\n'
                                                          'print(counter)',
                                                          '2',
                                                          'global tells Python that the assignment inside '
                                                          'increment() updates the module-level counter '
                                                          'instead of creating a local one.'),
                                                         ('Modify an enclosing variable with nonlocal',
                                                          'def make_counter():\n'
                                                          '    count = 0\n'
                                                          '\n'
                                                          '    def increment():\n'
                                                          '        nonlocal count\n'
                                                          '        count += 1\n'
                                                          '        return count\n'
                                                          '\n'
                                                          '    return increment\n'
                                                          '\n'
                                                          'counter = make_counter()\n'
                                                          'print(counter())\n'
                                                          'print(counter())\n'
                                                          'print(counter())',
                                                          '1\n2\n3',
                                                          'nonlocal lets the inner function update count in '
                                                          'its enclosing scope, and the closure keeps that '
                                                          'state between calls.'),
                                                         ('UnboundLocalError from an unguarded assignment',
                                                          'total = 100\n'
                                                          '\n'
                                                          'def spend(amount):\n'
                                                          '    try:\n'
                                                          '        total = total - amount\n'
                                                          '    except UnboundLocalError:\n'
                                                          '        return "Error: \'total\' is local here '
                                                          'because it is assigned in this function."\n'
                                                          '    return total\n'
                                                          '\n'
                                                          'print(spend(10))',
                                                          "Error: 'total' is local here because it is "
                                                          'assigned in this function.',
                                                          'Because total is assigned inside spend, Python '
                                                          'treats it as local for the whole function, so '
                                                          'reading it first raises UnboundLocalError.')],
                                            'interviews': [('What does the LEGB rule describe?',
                                                            'The order Python searches scopes: Local, '
                                                            'Enclosing, Global, then Built-in.',
                                                            'Python looks for a name in the innermost scope '
                                                            'first and keeps widening the search until it '
                                                            'finds a match or raises NameError.'),
                                                           ('What is local scope?',
                                                            'The names defined inside the current function.',
                                                            'A variable assigned inside a function is local '
                                                            'to that function by default and is not visible '
                                                            'outside it.'),
                                                           ('What is global scope?',
                                                            'The names defined at the top level of a module.',
                                                            'A global variable is visible throughout its '
                                                            'module, including inside functions, unless a '
                                                            'function creates its own local variable with '
                                                            'the same name.'),
                                                           ('What does the global keyword do inside a '
                                                            'function?',
                                                            'It declares that an assignment refers to the '
                                                            'existing module-level variable, not a new local '
                                                            'one.',
                                                            'Without global, an assignment to that name '
                                                            'inside the function would create a separate '
                                                            'local variable instead of updating the '
                                                            'module-level one.'),
                                                           ('What does the nonlocal keyword do?',
                                                            'It declares that an assignment refers to a '
                                                            'variable in the nearest enclosing function '
                                                            'scope.',
                                                            'nonlocal is used inside a nested function to '
                                                            'modify a variable that belongs to its enclosing '
                                                            'function, not the global scope.'),
                                                           ('Why does nonlocal not reach all the way to the '
                                                            "module's global scope?",
                                                            'Because it specifically targets the nearest '
                                                            'enclosing function scope, which is distinct '
                                                            'from global.',
                                                            'If a name exists only at global scope and not '
                                                            'in any enclosing function, using nonlocal for '
                                                            'it raises a SyntaxError.'),
                                                           ('What is a closure?',
                                                            'A nested function that remembers variables from '
                                                            "its enclosing function's scope even after that "
                                                            'function has returned.',
                                                            'The returned inner function keeps access to the '
                                                            'enclosing variables through its __closure__ '
                                                            'cells, which is how counters and accumulators '
                                                            'can be built without a class.'),
                                                           ('Why can reading a global variable inside a '
                                                            'function work without the global keyword?',
                                                            'Because reading a name only requires finding it '
                                                            'somewhere in the LEGB chain; only assignment '
                                                            'needs an explicit declaration.',
                                                            "A function can read a global variable's current "
                                                            'value freely; the global keyword is only '
                                                            'required when the function needs to assign a '
                                                            'new value to that same name.'),
                                                           ('What causes an UnboundLocalError?',
                                                            'Reading a local variable before it has been '
                                                            'assigned, when Python has already decided that '
                                                            'name is local.',
                                                            'Python decides at compile time whether a name '
                                                            'is local to a function based on whether it is '
                                                            'assigned anywhere in that function body, '
                                                            'including after the read.'),
                                                           ('Can two separate calls to the same closure '
                                                            'factory function produce independent state?',
                                                            'Yes, each call creates a new enclosing scope '
                                                            'with its own variables.',
                                                            'Calling a factory function like make_counter() '
                                                            'twice produces two independent closures, each '
                                                            'with its own separate copy of the enclosed '
                                                            'variable.'),
                                                           ('What is built-in scope?',
                                                            "The scope containing Python's built-in names, "
                                                            'such as len, print, and range.',
                                                            'Built-in scope is searched last in the LEGB '
                                                            'order, so a local or global variable with the '
                                                            'same name as a built-in would shadow it.'),
                                                           ('Does an if or for block create its own local '
                                                            'scope in Python?',
                                                            'No; only function (and similar) definitions '
                                                            'create a new scope.',
                                                            'Unlike some other languages, a variable '
                                                            'assigned inside an if or for block at module or '
                                                            'function level is still visible in the '
                                                            'surrounding function or module scope.'),
                                                           ('Why is relying heavily on global state often '
                                                            'discouraged?',
                                                            "Because it makes a function's behavior depend "
                                                            'on external state, which is harder to test and '
                                                            'reason about.',
                                                            'A function that only takes arguments and '
                                                            'returns a value can be tested in isolation, '
                                                            'while one that depends on a global variable '
                                                            'needs that variable set up correctly first.'),
                                                           ('What happens if you try to use nonlocal in a '
                                                            'function with no enclosing function?',
                                                            'Python raises a SyntaxError at compile time.',
                                                            'nonlocal requires an enclosing function scope '
                                                            'to bind to; using it in a top-level function '
                                                            'has no enclosing scope to reference.'),
                                                           ('How would you share a counter between two '
                                                            'completely unrelated functions without a class?',
                                                            'Use a shared global variable, or have both '
                                                            'functions close over the same enclosing '
                                                            'variable.',
                                                            'A module-level variable modified with global in '
                                                            'both functions is one common way; a shared '
                                                            'closure variable captured by both inner '
                                                            'functions is another.')],
                                            'exercises': [('Fix a global counter bug',
                                                           'Write a function that increments a module-level '
                                                           'total by a given amount using the global '
                                                           'keyword, then print the total after two calls.',
                                                           ['Declare global inside the function',
                                                            'Call the function twice with different amounts',
                                                            'Print the final total only once'],
                                                           '12',
                                                           'total = 0\n'
                                                           '\n'
                                                           'def add_to_total(amount):\n'
                                                           '    global total\n'
                                                           '    total += amount\n'
                                                           '\n'
                                                           'add_to_total(5)\n'
                                                           'add_to_total(7)\n'
                                                           'print(total)'),
                                                          ('Build a closure-based accumulator',
                                                           'Write a function that returns an inner function '
                                                           'which accumulates and returns a running sum each '
                                                           'time it is called, using nonlocal.',
                                                           ['Use a nonlocal variable for the running sum',
                                                            'Return the inner function from the outer '
                                                            'function',
                                                            'Call the returned function three times and '
                                                            'print each result'],
                                                           '10\n15\n17',
                                                           'def make_accumulator():\n'
                                                           '    total = 0\n'
                                                           '\n'
                                                           '    def add(value):\n'
                                                           '        nonlocal total\n'
                                                           '        total += value\n'
                                                           '        return total\n'
                                                           '\n'
                                                           '    return add\n'
                                                           '\n'
                                                           'accumulate = make_accumulator()\n'
                                                           'print(accumulate(10))\n'
                                                           'print(accumulate(5))\n'
                                                           'print(accumulate(2))'),
                                                          ('Demonstrate independent closures',
                                                           'Create two separate counters from the same '
                                                           'closure factory function and show that '
                                                           'incrementing one does not affect the other.',
                                                           ['Call the factory function twice to get two '
                                                            'independent counters',
                                                            'Increment the first counter twice and the '
                                                            'second counter once',
                                                            'Print both final values'],
                                                           '3\n2',
                                                           'def make_counter():\n'
                                                           '    count = 0\n'
                                                           '\n'
                                                           '    def increment():\n'
                                                           '        nonlocal count\n'
                                                           '        count += 1\n'
                                                           '        return count\n'
                                                           '\n'
                                                           '    return increment\n'
                                                           '\n'
                                                           'first_counter = make_counter()\n'
                                                           'second_counter = make_counter()\n'
                                                           '\n'
                                                           'first_counter()\n'
                                                           'first_counter()\n'
                                                           'second_counter()\n'
                                                           '\n'
                                                           'print(first_counter())\n'
                                                           'print(second_counter())')],
                                            'mcqs': [('What does the LEGB rule stand for?',
                                                      '',
                                                      'Local, Enclosing, Global, Built-in',
                                                      ['Local, External, General, Built-in',
                                                       'Loop, Exception, Global, Base',
                                                       'Local, Enclosing, Generic, Base'],
                                                      'LEGB describes the order Python searches scopes when '
                                                      'resolving a name.'),
                                                     ('What keyword lets a function assign to a module-level '
                                                      'variable?',
                                                      '',
                                                      'global',
                                                      ['nonlocal', 'static', 'external'],
                                                      'global tells Python that an assignment inside the '
                                                      'function should update the existing module-level '
                                                      'variable.'),
                                                     ('What keyword lets a nested function modify a variable '
                                                      'from its enclosing function?',
                                                      '',
                                                      'nonlocal',
                                                      ['global', 'outer', 'enclosing'],
                                                      'nonlocal binds an assignment to the nearest enclosing '
                                                      "function's variable rather than creating a new local "
                                                      'one.'),
                                                     ('What does Python do if a function assigns to a name '
                                                      'without declaring it global or nonlocal?',
                                                      '',
                                                      'It creates a new local variable',
                                                      ['It automatically updates the matching global '
                                                       'variable',
                                                       'It raises an error immediately',
                                                       'It ignores the assignment'],
                                                      'Without global or nonlocal, any assigned name inside '
                                                      'a function is treated as local to that function.'),
                                                     ('What is a closure?',
                                                      '',
                                                      'A nested function that retains access to its '
                                                      "enclosing function's variables",
                                                      ['A function that cannot accept arguments',
                                                       'A way to permanently delete a variable',
                                                       'A built-in Python data type'],
                                                      'A closure is created when an inner function '
                                                      'references a variable from an enclosing function that '
                                                      'has already returned.'),
                                                     ('What commonly causes an UnboundLocalError?',
                                                      '',
                                                      'Reading a variable before assigning it, when Python '
                                                      'has already treated that name as local',
                                                      ['Using a variable that was never defined anywhere',
                                                       'Importing a module twice',
                                                       'Calling a function recursively'],
                                                      'Python determines a name is local for the whole '
                                                      'function body if it is assigned anywhere in that '
                                                      'function, which can make an earlier read fail.'),
                                                     ('Do if and for blocks create their own separate scope '
                                                      'in Python?',
                                                      '',
                                                      'No, only function definitions (and similar) create a '
                                                      'new scope',
                                                      ['Yes, every block has its own scope',
                                                       'Only for loops create a new scope',
                                                       'Only if statements create a new scope'],
                                                      "Unlike block-scoped languages, Python's if and for "
                                                      'blocks share the scope of their enclosing function or '
                                                      'module.'),
                                                     ('What scope is searched last when Python resolves a '
                                                      'name?',
                                                      '',
                                                      'Built-in scope',
                                                      ['Local scope', 'Enclosing scope', 'Global scope'],
                                                      'Built-in scope, containing names like len and print, '
                                                      'is checked only after local, enclosing, and global '
                                                      'scopes fail to match.'),
                                                     ('Why do two separate calls to the same closure factory '
                                                      'function produce independent counters?',
                                                      '',
                                                      'Each call creates its own new enclosing scope with '
                                                      'separate variables',
                                                      ['Because Python shares a single hidden global counter',
                                                       'Because nonlocal always resets to zero',
                                                       'Because closures cannot hold state'],
                                                      'Each invocation of the factory function creates a '
                                                      'fresh local scope that the returned inner function '
                                                      'closes over independently.'),
                                                     ('What error occurs if nonlocal is used in a function '
                                                      'with no enclosing function scope?',
                                                      '',
                                                      'A SyntaxError at compile time',
                                                      ['A silent no-op',
                                                       'An UnboundLocalError at runtime',
                                                       'Python automatically falls back to global'],
                                                      'nonlocal requires an enclosing function scope to bind '
                                                      'to, so using it with none available fails to '
                                                      'compile.')]},
            'legb-rule-in-practice': {'title': 'The LEGB Rule in Practice',
                                      'introduction': 'The LEGB rule (Local, Enclosing, Global, Built-in) '
                                                      'describes the exact order Python searches when '
                                                      'resolving a name. This lesson traces that search '
                                                      'order through concrete examples, including a name '
                                                      'that is shadowed at an inner scope.',
                                      'definition': 'The LEGB rule is the fixed order (Local, Enclosing, '
                                                    'Global, Built-in) Python uses to resolve a referenced '
                                                    'name, stopping at the first scope where that name is '
                                                    'found.',
                                      'objectives': ['Trace how Python resolves a name through Local, '
                                                     'Enclosing, Global, and Built-in scope in order.',
                                                     'Demonstrate a local variable shadowing a global '
                                                     'variable of the same name.',
                                                     'Demonstrate an enclosing variable shadowing a global '
                                                     'variable of the same name.',
                                                     'Explain what happens when a name is not found in any '
                                                     'of the four scopes.'],
                                      'syntax': 'A name reference inside a function first checks local '
                                                'scope, then any enclosing function scopes (innermost '
                                                'first), then global (module) scope, then built-in scope, '
                                                'using the first match found.',
                                      'real_world': 'Understanding LEGB explains why a local parameter named '
                                                    'list inside a function temporarily shadows the built-in '
                                                    'list type within that function, which can otherwise '
                                                    'cause confusing bugs.',
                                      'common_mistake': 'Naming a local variable the same as a built-in '
                                                        '(like list, str, or len) shadows that built-in '
                                                        'within the function, so later code in that same '
                                                        'function that expects the real built-in behavior '
                                                        'breaks unexpectedly.',
                                      'best_practices': 'Avoid naming local variables the same as built-ins '
                                                        'or module-level globals unless shadowing is '
                                                        'genuinely intended, and use distinct, descriptive '
                                                        'names to avoid ambiguity about which scope a name '
                                                        'refers to.',
                                      'note': 'LEGB resolution happens at each individual name reference; a '
                                              'function can have some names resolved locally and other names '
                                              'in the same function resolved globally or from a built-in, '
                                              'depending on where each name was last assigned.',
                                      'summary': 'LEGB searches Local, then Enclosing, then Global, then '
                                                 'Built-in scope, stopping at the first match. Shadowing a '
                                                 'built-in or global name locally can cause confusing bugs '
                                                 'if not intended.',
                                      'examples': [('A local variable shadows a global of the same name',
                                                    'message = "global message"\n'
                                                    '\n'
                                                    'def show_message():\n'
                                                    '    message = "local message"\n'
                                                    '    print(message)\n'
                                                    '\n'
                                                    'show_message()\n'
                                                    'print(message)',
                                                    'local message\nglobal message',
                                                    "The function's local message shadows the global one "
                                                    'inside the function, while the global remains '
                                                    'unaffected outside it.'),
                                                   ('An enclosing variable is found before the global one',
                                                    'value = "global value"\n'
                                                    '\n'
                                                    'def outer():\n'
                                                    '    value = "enclosing value"\n'
                                                    '\n'
                                                    '    def inner():\n'
                                                    '        print(value)\n'
                                                    '\n'
                                                    '    inner()\n'
                                                    '\n'
                                                    'outer()',
                                                    'enclosing value',
                                                    "inner() finds value in its enclosing scope (outer's "
                                                    'local scope) before Python would ever check the '
                                                    "module's global scope."),
                                                   ('Shadowing a built-in name locally',
                                                    'def summarize(list):\n'
                                                    '    return len(list)\n'
                                                    '\n'
                                                    'print(summarize([1, 2, 3]))\n'
                                                    'print(len([4, 5]))',
                                                    '3\n2',
                                                    'Naming the parameter list shadows the built-in list '
                                                    "type only within summarize's local scope; len is "
                                                    'unaffected since it was never shadowed.')],
                                      'interviews': [('What does LEGB stand for?',
                                                      'Local, Enclosing, Global, Built-in.',
                                                      'These are the four scopes Python checks, in that '
                                                      'order, when resolving a name.'),
                                                     ('Which scope does Python check first when resolving a '
                                                      'name inside a function?',
                                                      'Local scope.',
                                                      'If the name is found as a local variable inside the '
                                                      'current function, Python stops searching '
                                                      'immediately.'),
                                                     ('What happens if a name is not found in local, '
                                                      'enclosing, or global scope?',
                                                      'Python checks built-in scope; if still not found '
                                                      'there, it raises a NameError.',
                                                      'Built-in scope is the final fallback, covering names '
                                                      'like len, print, and range.'),
                                                     ('What does it mean for a local variable to shadow a '
                                                      'global variable?',
                                                      'A local variable with the same name takes priority '
                                                      "within the function, hiding the global variable's "
                                                      "value for that function's code.",
                                                      'The global variable itself is unaffected outside the '
                                                      'function; shadowing only applies within the '
                                                      "function's local scope."),
                                                     ('In nested functions, which scope is checked before '
                                                      'global scope?',
                                                      'Enclosing scope, meaning the nearest containing '
                                                      "function's local scope.",
                                                      'If an enclosing function has a variable with that '
                                                      'name, it is used before Python ever checks the '
                                                      "module's global scope."),
                                                     ('What happens if a function parameter has the same '
                                                      'name as a built-in, like list?',
                                                      'The parameter shadows the built-in name within that '
                                                      "function's local scope.",
                                                      'Code inside that function that tries to use list(...) '
                                                      'as the built-in type constructor would instead be '
                                                      'calling whatever was passed as the parameter.'),
                                                     ('Does shadowing a built-in name locally affect code '
                                                      'outside that function?',
                                                      "No, the shadowing is confined to the function's local "
                                                      'scope; the built-in remains unaffected elsewhere.',
                                                      'Once that function returns, any other code using the '
                                                      'real built-in name is unaffected by the earlier '
                                                      'shadowing.'),
                                                     ('If two enclosing functions both define a variable '
                                                      'with the same name, which one does an innermost '
                                                      'function see?',
                                                      "The nearest (innermost) enclosing function's "
                                                      'variable.',
                                                      'LEGB checks enclosing scopes from the innermost '
                                                      'outward, so the closest enclosing definition wins.'),
                                                     ('Why is it generally discouraged to name a local '
                                                      'variable the same as a well-known built-in?',
                                                      'It can cause confusing bugs if later code in the same '
                                                      'scope expects the real built-in behavior.',
                                                      'Choosing a distinct name avoids ambiguity about '
                                                      'whether a reference means the built-in or the locally '
                                                      'shadowed value.'),
                                                     ('What determines whether Python treats a name as local '
                                                      'to a function?',
                                                      'Whether that name is assigned anywhere in the '
                                                      "function's body (without global or nonlocal).",
                                                      'This is decided at compile time for the whole '
                                                      'function, not just from the point of the assignment '
                                                      'onward.'),
                                                     ('Can a function read a global variable without '
                                                      'declaring global if it never assigns to that name?',
                                                      'Yes, reading a global variable requires no special '
                                                      'declaration; only assigning to it does.',
                                                      'global is only needed when the function needs to '
                                                      'modify the module-level variable, not merely read its '
                                                      'current value.'),
                                                     ('What scope would os or print normally be resolved '
                                                      'from inside a typical function?',
                                                      'Built-in scope, assuming they are not shadowed by a '
                                                      'local, enclosing, or global name.',
                                                      'print and many other common names live in built-in '
                                                      'scope unless something earlier in the LEGB chain '
                                                      'redefines them.'),
                                                     ('If a module accidentally defines its own function '
                                                      "named len, what happens to that module's calls to "
                                                      'len(...)?',
                                                      "They call the module's own len function instead of "
                                                      'the built-in, since global scope is checked before '
                                                      'built-in scope.',
                                                      'This is a real risk of accidentally redefining a '
                                                      'built-in name at module level, since it then shadows '
                                                      'the built-in for the entire module.'),
                                                     ('Why does Python check Local before Enclosing before '
                                                      'Global before Built-in, rather than some other order?',
                                                      'This order lets the most specific, closest-defined '
                                                      'meaning of a name take priority over more general '
                                                      'ones.',
                                                      'A local variable is assumed most relevant to the '
                                                      'current function, while a built-in is the most '
                                                      'general, catch-all fallback.'),
                                                     ('How would you deliberately force a function to use '
                                                      'the global version of a name instead of a local one '
                                                      'with the same name?',
                                                      'Declare that name with the global keyword before '
                                                      'assigning to it in the function.',
                                                      'Without the global keyword, any assignment to that '
                                                      'name inside the function creates a new local variable '
                                                      'instead of referring to the existing global one.')],
                                      'exercises': [('Trace global vs local resolution with print statements',
                                                     'Create a module-level variable and a function with a '
                                                     'local variable of the same name, and print the value '
                                                     'seen inside the function and after the function '
                                                     'returns to show that local and global values are '
                                                     'independent.',
                                                     ['Define a global variable',
                                                      'Reassign a local variable with the same name inside a '
                                                      'function',
                                                      'Print the value both inside and after the function '
                                                      'call'],
                                                     '0\n100',
                                                     'counter = 100\n'
                                                     '\n'
                                                     'def reset_counter():\n'
                                                     '    counter = 0\n'
                                                     '    print(counter)\n'
                                                     '\n'
                                                     'reset_counter()\n'
                                                     'print(counter)'),
                                                    ('Demonstrate enclosing scope resolution',
                                                     'Write a nested function structure where an inner '
                                                     'function reads a variable defined in its enclosing '
                                                     'function rather than a module-level global of the same '
                                                     'name, and print the result to confirm which value was '
                                                     'used.',
                                                     ['Define a module-level global and a differently-valued '
                                                      'enclosing variable with the same name',
                                                      'Have the inner function simply read (not reassign) '
                                                      'that name',
                                                      'Print the value the inner function sees'],
                                                     'enclosing label',
                                                     'label = "global label"\n'
                                                     '\n'
                                                     'def build_report():\n'
                                                     '    label = "enclosing label"\n'
                                                     '\n'
                                                     '    def render():\n'
                                                     '        return label\n'
                                                     '\n'
                                                     '    return render()\n'
                                                     '\n'
                                                     'print(build_report())'),
                                                    ('Observe a shadowed built-in name',
                                                     'Write a function that takes a parameter named str, and '
                                                     'inside the function print whatever it was called with '
                                                     'to demonstrate that the parameter shadows the built-in '
                                                     "str type within that function's local scope.",
                                                     ['Name the function parameter str',
                                                      'Call the function with two different kinds of '
                                                      'arguments',
                                                      "Print the parameter's value each time"],
                                                     'hello\n42',
                                                     'def describe(str):\n'
                                                     '    print(str)\n'
                                                     '\n'
                                                     'describe("hello")\n'
                                                     'describe(42)')],
                                      'mcqs': [('What does LEGB stand for?',
                                                '',
                                                'Local, Enclosing, Global, Built-in',
                                                ['Local, External, General, Base',
                                                 'Loop, Exception, Global, Base',
                                                 'Local, Enclosing, Generic, Base'],
                                                'LEGB names the four scopes Python searches, in order, when '
                                                'resolving a name.'),
                                               ('Which scope is checked first when resolving a name inside a '
                                                'function?',
                                                '',
                                                'Local scope',
                                                ['Built-in scope', 'Global scope', 'Enclosing scope'],
                                                "Python always checks the current function's local scope "
                                                'before any wider scope.'),
                                               ('What happens when a local variable has the same name as a '
                                                'global variable?',
                                                '',
                                                'The local variable shadows the global one within that '
                                                'function',
                                                ['Python raises a NameError immediately',
                                                 'The global variable is permanently deleted',
                                                 'Both variables are merged into one value'],
                                                'Shadowing only affects name resolution within the function; '
                                                'the global variable outside is unaffected.'),
                                               ('In nested functions, which scope is checked before global '
                                                'scope?',
                                                '',
                                                'Enclosing scope',
                                                ['Built-in scope',
                                                 'Local scope of an unrelated function',
                                                 "The operating system's environment variables"],
                                                "The nearest enclosing function's scope is checked before "
                                                'Python falls back to global scope.'),
                                               ('What happens if a function parameter is named the same as a '
                                                'built-in like list?',
                                                '',
                                                'The parameter shadows the built-in name within that '
                                                "function's local scope",
                                                ['Python raises a SyntaxError',
                                                 'The built-in list type is deleted permanently',
                                                 'Nothing changes; built-ins cannot be shadowed'],
                                                'A local name, including a parameter, takes priority over a '
                                                'built-in with the same name inside that function.'),
                                               ('Does shadowing a built-in name inside one function affect '
                                                'other functions?',
                                                '',
                                                "No, the shadowing is confined to that function's local "
                                                'scope',
                                                ['Yes, it changes the built-in everywhere',
                                                 'Yes, but only for the rest of that program run',
                                                 'Only if the function is called more than once'],
                                                "Local shadowing does not affect the built-in's meaning "
                                                "anywhere outside that specific function's scope."),
                                               ('What determines whether a name is treated as local '
                                                'throughout a function?',
                                                '',
                                                'Whether that name is assigned anywhere in the function body',
                                                ['Whether the name is used in a print statement',
                                                 'Whether the function has a return statement',
                                                 'Whether the function is defined at module level'],
                                                'Python decides locality for the whole function body at '
                                                'compile time, based on any assignment to that name.'),
                                               ('Can a function read a global variable without using the '
                                                'global keyword?',
                                                '',
                                                'Yes, reading does not require any special declaration',
                                                ['No, every global access requires the global keyword',
                                                 'Only if the variable is a number',
                                                 'Only inside a class method'],
                                                'The global keyword is only required when a function needs '
                                                'to assign to (not merely read) a global variable.'),
                                               ('If a module accidentally defines its own function named '
                                                "len, what happens to that module's calls to len(...)?",
                                                '',
                                                "They call the module's own len function instead of the "
                                                'built-in',
                                                ['They always raise a TypeError',
                                                 'Python automatically renames the conflicting function',
                                                 'Nothing changes; built-ins always take priority'],
                                                'Global scope is checked before built-in scope, so a '
                                                'module-level redefinition shadows the built-in throughout '
                                                'that module.'),
                                               ('Why does LEGB check Local before Built-in rather than the '
                                                'reverse?',
                                                '',
                                                'So the most specific, closest-defined meaning of a name '
                                                'takes priority',
                                                ['Because built-in scope is checked first in Python 2 only',
                                                 'Because local variables are always built-ins in disguise',
                                                 'There is no defined order; it is random'],
                                                "LEGB's ordering favors the most locally relevant definition "
                                                'of a name before falling back to more general scopes.')]},
            'closures-and-enclosing-scope-in-depth': {'title': 'Closures and Enclosing Scope in Depth',
                                                      'introduction': 'A closure is a function that '
                                                                      'remembers variables from its '
                                                                      'enclosing scope, even after that '
                                                                      'enclosing function has finished '
                                                                      'running. This lesson goes deeper into '
                                                                      'closures, including inspecting what a '
                                                                      'closure actually captures and a '
                                                                      'common pitfall with closures created '
                                                                      'inside a loop.',
                                                      'definition': 'A closure is a nested function object '
                                                                    'that retains references to variables '
                                                                    "from its enclosing function's scope, "
                                                                    'accessible later even though the '
                                                                    'enclosing function has already '
                                                                    'returned.',
                                                      'objectives': ["Inspect a closure's captured variables "
                                                                     'using its __closure__ attribute.',
                                                                     'Explain why closures created inside a '
                                                                     'loop can unexpectedly share the loop '
                                                                     "variable's final value.",
                                                                     'Fix a loop-closure pitfall using a '
                                                                     'default argument to capture the value '
                                                                     'at definition time.',
                                                                     'Describe a practical use case for '
                                                                     'closures, such as a configurable '
                                                                     'function factory.'],
                                                      'syntax': 'A closure forms automatically when an inner '
                                                                'function references a name from its '
                                                                'enclosing function; func.__closure__ is a '
                                                                'tuple of cell objects holding the captured '
                                                                'values, and '
                                                                'func.__closure__[i].cell_contents reveals a '
                                                                'captured value.',
                                                      'real_world': 'A function factory that creates several '
                                                                    'specialized validator or formatter '
                                                                    'functions, each remembering its own '
                                                                    'configuration value, is a common '
                                                                    'practical use of closures.',
                                                      'common_mistake': 'Defining multiple closures inside a '
                                                                        'loop that all reference the loop '
                                                                        'variable directly captures a '
                                                                        'reference to that same variable, '
                                                                        'not its value at each iteration, so '
                                                                        'all the closures end up seeing the '
                                                                        "loop variable's final value after "
                                                                        'the loop ends.',
                                                      'best_practices': 'When a closure must capture a loop '
                                                                        "variable's value at each iteration, "
                                                                        'bind it using a default argument '
                                                                        '(such as def inner(value=value):) '
                                                                        'rather than relying on the loop '
                                                                        'variable directly.',
                                                      'note': 'Python closures capture variables by '
                                                              "reference to the enclosing scope's cell, not "
                                                              'by taking a snapshot of the value at the '
                                                              'moment the closure is created, which is '
                                                              'exactly why the loop pitfall occurs.',
                                                      'summary': 'A closure captures variables from its '
                                                                 'enclosing scope by reference, inspectable '
                                                                 'via __closure__. Closures created in a '
                                                                 'loop can all end up referencing the same '
                                                                 'final loop variable value unless that '
                                                                 'value is explicitly captured with a '
                                                                 'default argument.',
                                                      'examples': [("Inspect a closure's captured variable",
                                                                    'def make_multiplier(factor):\n'
                                                                    '    def multiply(value):\n'
                                                                    '        return value * factor\n'
                                                                    '    return multiply\n'
                                                                    '\n'
                                                                    'times_three = make_multiplier(3)\n'
                                                                    'print(times_three(5))\n'
                                                                    'print(times_three.__closure__[0].cell_contents)',
                                                                    '15\n3',
                                                                    "times_three's __closure__ holds a cell "
                                                                    'referencing factor, whose cell_contents '
                                                                    'reveals the captured value, 3.'),
                                                                   ('The loop-closure pitfall',
                                                                    'functions = []\n'
                                                                    'for i in range(3):\n'
                                                                    '    def show():\n'
                                                                    '        return i\n'
                                                                    '    functions.append(show)\n'
                                                                    '\n'
                                                                    'print([func() for func in functions])',
                                                                    '[2, 2, 2]',
                                                                    'All three closures reference the same '
                                                                    'shared variable i, which holds 2 (its '
                                                                    'final value) by the time any of them is '
                                                                    'called.'),
                                                                   ('Fix the loop-closure pitfall with a '
                                                                    'default argument',
                                                                    'functions = []\n'
                                                                    'for i in range(3):\n'
                                                                    '    def show(i=i):\n'
                                                                    '        return i\n'
                                                                    '    functions.append(show)\n'
                                                                    '\n'
                                                                    'print([func() for func in functions])',
                                                                    '[0, 1, 2]',
                                                                    'The default argument i=i is evaluated '
                                                                    'once per loop iteration at definition '
                                                                    'time, giving each closure its own '
                                                                    'captured value.')],
                                                      'interviews': [('What does a closure capture from its '
                                                                      'enclosing scope?',
                                                                      'References to the variables it uses '
                                                                      'from the enclosing function, not just '
                                                                      'their values at creation time.',
                                                                      'This is why a closure can see later '
                                                                      'changes to an enclosing variable, '
                                                                      'since it holds a reference to the '
                                                                      'same cell, not a frozen copy.'),
                                                                     ('How can you inspect what a closure '
                                                                      'captured?',
                                                                      'Through its __closure__ attribute, a '
                                                                      'tuple of cell objects.',
                                                                      "Each cell's .cell_contents attribute "
                                                                      'reveals the actual captured value.'),
                                                                     ('Why do multiple closures created in a '
                                                                      'loop often end up seeing the same '
                                                                      'final value?',
                                                                      'Because they all capture a reference '
                                                                      'to the same loop variable, which '
                                                                      'keeps its last assigned value after '
                                                                      'the loop ends.',
                                                                      'The closures do not each get their '
                                                                      'own private copy of the loop '
                                                                      'variable; they share the one variable '
                                                                      'that the loop keeps reassigning.'),
                                                                     ('How do you fix the loop-closure '
                                                                      'pitfall?',
                                                                      'Capture the current value explicitly '
                                                                      'using a default argument, such as def '
                                                                      'inner(value=value):.',
                                                                      "A default argument's value is "
                                                                      'evaluated and bound once, at function '
                                                                      'definition time, rather than looked '
                                                                      'up again later.'),
                                                                     ("When is a default argument's value "
                                                                      'evaluated?',
                                                                      'At the time the function is defined, '
                                                                      'not each time it is called.',
                                                                      'This is exactly why def '
                                                                      'inner(value=value): captures the '
                                                                      "current loop iteration's value rather "
                                                                      'than a shared reference to the loop '
                                                                      'variable.'),
                                                                     ('What is a practical real-world use '
                                                                      'for closures?',
                                                                      'A function factory that produces '
                                                                      'several specialized functions, each '
                                                                      'remembering its own configuration.',
                                                                      'For example, make_multiplier(3) and '
                                                                      'make_multiplier(5) each return a '
                                                                      'function remembering a different '
                                                                      'factor.'),
                                                                     ('Does a closure keep an enclosing '
                                                                      "function's variables alive after that "
                                                                      'function has returned?',
                                                                      'Yes, as long as the closure still '
                                                                      'references them.',
                                                                      'Python keeps the referenced variables '
                                                                      'alive in a cell as long as any '
                                                                      'closure still needs them, even though '
                                                                      'the enclosing function call has '
                                                                      'already completed.'),
                                                                     ('What type of object does accessing '
                                                                      '__closure__ on a function return?',
                                                                      'A tuple of cell objects (or None if '
                                                                      'the function captured nothing).',
                                                                      'Each cell corresponds to one captured '
                                                                      'enclosing variable the inner function '
                                                                      'actually uses.'),
                                                                     ('If a closure does not reference any '
                                                                      'enclosing variable, what is its '
                                                                      '__closure__ attribute?',
                                                                      'None.',
                                                                      '__closure__ is only populated with '
                                                                      'cells for variables the inner '
                                                                      'function actually references from an '
                                                                      'enclosing scope.'),
                                                                     ('Would using nonlocal instead of a '
                                                                      'default argument fix the loop-closure '
                                                                      'pitfall?',
                                                                      'No, nonlocal only lets you reassign '
                                                                      'an enclosing variable; it does not '
                                                                      'create a separate snapshot per '
                                                                      'iteration.',
                                                                      'The pitfall is about sharing one '
                                                                      'variable across closures, and '
                                                                      'nonlocal does not change which '
                                                                      'variable is being shared.'),
                                                                     ("What is cell_contents on a closure's "
                                                                      'cell object?',
                                                                      'The actual current value being '
                                                                      'referenced by that captured variable.',
                                                                      'func.__closure__[0].cell_contents '
                                                                      'retrieves the value of the first '
                                                                      'captured enclosing variable at the '
                                                                      'time it is accessed.'),
                                                                     ('Is the loop-closure pitfall specific '
                                                                      'to for loops, or could it happen with '
                                                                      'while loops too?',
                                                                      'It can happen with any loop construct '
                                                                      'where multiple closures are created '
                                                                      'and all reference the same reassigned '
                                                                      'enclosing variable.',
                                                                      'The underlying cause, shared '
                                                                      'reference to one variable across '
                                                                      'iterations, is not limited to the '
                                                                      'for-loop syntax specifically.'),
                                                                     ('Why does def inner(value=value): work '
                                                                      'as a fix for the pitfall?',
                                                                      'Because the default value is '
                                                                      'evaluated and bound to the function '
                                                                      'once, at the moment that particular '
                                                                      'def statement runs during that loop '
                                                                      'iteration.',
                                                                      "Each iteration's def statement "
                                                                      'creates a separate function with its '
                                                                      'own bound default value, rather than '
                                                                      'all functions sharing one enclosing '
                                                                      'variable.'),
                                                                     ('What happens to the original '
                                                                      "enclosing variable's value as the "
                                                                      "loop continues, from the closures' "
                                                                      'point of view, before the fix is '
                                                                      'applied?',
                                                                      'Every closure still sees whatever the '
                                                                      "enclosing variable's value ends up "
                                                                      'being, since they all reference the '
                                                                      'same cell.',
                                                                      'This is precisely the '
                                                                      'shared-reference behavior that makes '
                                                                      'unfixed loop-created closures all '
                                                                      "report the loop's final value."),
                                                                     ('What is an alternative way to avoid '
                                                                      'the loop-closure pitfall besides a '
                                                                      'default argument?',
                                                                      "Wrap the inner function's creation "
                                                                      'inside its own small factory function '
                                                                      'called per iteration, which naturally '
                                                                      'creates a fresh local scope capturing '
                                                                      'the value distinctly.',
                                                                      'This is a slightly more verbose but '
                                                                      'equally valid alternative to the '
                                                                      'common default-argument fix.')],
                                                      'exercises': [('Build and inspect a configurable '
                                                                     'greeter closure',
                                                                     'Write a function factory that returns '
                                                                     'a closure remembering a greeting '
                                                                     'prefix, call it to build two different '
                                                                     'greeters, and print both greetings '
                                                                     "plus one closure's captured prefix via "
                                                                     '__closure__.',
                                                                     ['Return a nested function that uses '
                                                                      'the enclosing prefix variable',
                                                                      'Create two different greeter closures '
                                                                      'with different prefixes',
                                                                      'Print both greetings and one '
                                                                      "closure's captured cell_contents"],
                                                                     'Hello, Asha!\nHi, Ravi!\nHello',
                                                                     'def make_greeter(prefix):\n'
                                                                     '    def greet(name):\n'
                                                                     '        return f"{prefix}, {name}!"\n'
                                                                     '    return greet\n'
                                                                     '\n'
                                                                     'hello_greeter = make_greeter("Hello")\n'
                                                                     'hi_greeter = make_greeter("Hi")\n'
                                                                     '\n'
                                                                     'print(hello_greeter("Asha"))\n'
                                                                     'print(hi_greeter("Ravi"))\n'
                                                                     'print(hello_greeter.__closure__[0].cell_contents)'),
                                                                    ('Demonstrate the loop-closure pitfall',
                                                                     'Create three closures inside a loop '
                                                                     'that all reference the loop variable '
                                                                     'without capturing it, call all three '
                                                                     'after the loop ends, and print the '
                                                                     'results to show they all share the '
                                                                     "loop's final value.",
                                                                     ['Create the closures inside a for loop '
                                                                      'without a default-argument fix',
                                                                      'Call all three closures only after '
                                                                      'the loop has finished',
                                                                      'Print the list of all three results'],
                                                                     '[30, 30, 30]',
                                                                     'multipliers = []\n'
                                                                     'for factor in range(1, 4):\n'
                                                                     '    def multiply(value):\n'
                                                                     '        return value * factor\n'
                                                                     '    multipliers.append(multiply)\n'
                                                                     '\n'
                                                                     'print([func(10) for func in '
                                                                     'multipliers])'),
                                                                    ('Fix the pitfall using a default '
                                                                     'argument',
                                                                     'Fix the previous multiplier closures '
                                                                     'so each one correctly remembers its '
                                                                     "own loop iteration's factor, using a "
                                                                     'default argument, and print the '
                                                                     'corrected list of results.',
                                                                     ['Use a default argument to capture the '
                                                                      "loop variable's value at definition "
                                                                      'time',
                                                                      'Create the closures inside the same '
                                                                      'kind of loop',
                                                                      'Print the corrected list of three '
                                                                      'distinct results'],
                                                                     '[10, 20, 30]',
                                                                     'multipliers = []\n'
                                                                     'for factor in range(1, 4):\n'
                                                                     '    def multiply(value, '
                                                                     'factor=factor):\n'
                                                                     '        return value * factor\n'
                                                                     '    multipliers.append(multiply)\n'
                                                                     '\n'
                                                                     'print([func(10) for func in '
                                                                     'multipliers])')],
                                                      'mcqs': [('What does a closure capture from its '
                                                                'enclosing scope by default?',
                                                                '',
                                                                'A reference to the variable, not a frozen '
                                                                'copy of its value',
                                                                ["A deep copy of the enclosing scope's "
                                                                 'entire namespace',
                                                                 "Only the variable's type, not its value",
                                                                 'Nothing; closures cannot access enclosing '
                                                                 'variables'],
                                                                'Closures reference the same cell as the '
                                                                'enclosing variable, so they can see later '
                                                                'changes to it.'),
                                                               ("How can you inspect a function's captured "
                                                                'closure variables?',
                                                                '',
                                                                'Through its __closure__ attribute',
                                                                ['Through its __globals__ attribute',
                                                                 'Through its __doc__ attribute',
                                                                 'Closures cannot be inspected at runtime'],
                                                                '__closure__ is a tuple of cell objects '
                                                                "holding the function's captured enclosing "
                                                                'variables.'),
                                                               ('Why do multiple closures created in an '
                                                                'unfixed loop often report the same final '
                                                                'value?',
                                                                '',
                                                                'They all reference the same shared loop '
                                                                'variable, which keeps its last value after '
                                                                'the loop ends',
                                                                ['Python only allows one closure per loop',
                                                                 'The loop variable is deleted after each '
                                                                 'iteration',
                                                                 'Closures cannot be created inside loops at '
                                                                 'all'],
                                                                'All the closures share one reference to the '
                                                                'same enclosing variable rather than '
                                                                'capturing a separate value each iteration.'),
                                                               ('What is the standard fix for the '
                                                                'loop-closure pitfall?',
                                                                '',
                                                                'Capture the current value with a default '
                                                                'argument, such as def inner(value=value):',
                                                                ['Use a while loop instead of a for loop',
                                                                 'Avoid using functions inside loops '
                                                                 'entirely',
                                                                 'Use the global keyword inside the inner '
                                                                 'function'],
                                                                'A default argument is evaluated once at '
                                                                'function definition time, capturing that '
                                                                "iteration's value distinctly."),
                                                               ("When is a function's default argument value "
                                                                'evaluated?',
                                                                '',
                                                                'At the time the function is defined',
                                                                ['Every time the function is called',
                                                                 'Only the first time the function is called',
                                                                 'Never, unless explicitly requested'],
                                                                'Default argument values are bound once, '
                                                                'when the def statement executes, which is '
                                                                'the key to fixing the loop-closure '
                                                                'pitfall.'),
                                                               ('What does func.__closure__[0].cell_contents '
                                                                'represent?',
                                                                '',
                                                                'The current value of the first variable '
                                                                'captured from an enclosing scope',
                                                                ["The function's source code as a string",
                                                                 'The number of times the function has been '
                                                                 'called',
                                                                 "The function's return type"],
                                                                'cell_contents exposes the actual value '
                                                                'being referenced by a captured enclosing '
                                                                'variable.'),
                                                               ('What is __closure__ for a function that '
                                                                'captures no enclosing variables?',
                                                                '',
                                                                'None',
                                                                ['An empty string',
                                                                 'Zero',
                                                                 'A KeyError is raised when accessed'],
                                                                '__closure__ is only populated when the '
                                                                'function actually references one or more '
                                                                'enclosing-scope variables.'),
                                                               ('Does using nonlocal instead of a default '
                                                                'argument fix the loop-closure pitfall?',
                                                                '',
                                                                'No, nonlocal only allows reassigning the '
                                                                'shared enclosing variable',
                                                                ['Yes, nonlocal creates a separate copy per '
                                                                 'closure',
                                                                 'Yes, but only in Python 2',
                                                                 'nonlocal and default arguments behave '
                                                                 'identically here'],
                                                                'nonlocal does not change the fact that all '
                                                                'closures still share one underlying '
                                                                'enclosing variable.'),
                                                               ('What is a practical real-world use case for '
                                                                'closures?',
                                                                '',
                                                                'A function factory producing several '
                                                                'specialized functions, each remembering its '
                                                                'own configuration',
                                                                ['Permanently disabling garbage collection',
                                                                 'Replacing all for loops in a program',
                                                                 'Converting a function into a class '
                                                                 'automatically'],
                                                                'Closures are commonly used to build '
                                                                'configurable functions that each remember '
                                                                'distinct captured state.'),
                                                               ('Is the loop-closure pitfall limited to for '
                                                                'loops specifically?',
                                                                '',
                                                                'No, it can occur with any loop where '
                                                                'multiple closures share one reassigned '
                                                                'enclosing variable',
                                                                ['Yes, it only happens with for loops',
                                                                 'Yes, it only happens with while loops',
                                                                 'No, it only happens with recursive '
                                                                 'functions'],
                                                                'The pitfall stems from reference sharing '
                                                                'across a reassigned variable, not from the '
                                                                'specific loop syntax used.')]}}}
