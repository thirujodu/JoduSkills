"""Module #12: Modules and Packages. 5 topics, authored and subprocess-verified."""

MODULE = {'slug': 'python-modules-and-packages',
 'title': 'Modules and Packages',
 'description': 'Import standard-library code, create custom modules, and structure reusable Python files.',
 'number': 12,
 'tier': 'INTERMEDIATE',
 'topics': {'creating-and-importing-modules': {'title': 'Creating and Importing Modules',
                                               'introduction': 'As programs grow, splitting code into '
                                                               'separate files keeps each one focused and '
                                                               'reusable. This lesson imports functions from '
                                                               "Python's standard library and from a custom "
                                                               'module file, and uses the __name__ variable '
                                                               'to control what runs only when a file is '
                                                               'executed directly.',
                                               'definition': 'A module is a single Python file containing '
                                                             'reusable code, such as functions, classes, or '
                                                             'variables, that can be imported into another '
                                                             'file; a package is a directory of related '
                                                             'modules.',
                                               'objectives': ['Import a module from the standard library '
                                                              'using import and from...import.',
                                                              'Create a custom module file and import a '
                                                              'function from it.',
                                                              'Use the if __name__ == "__main__": guard to '
                                                              'separate reusable code from script-only code.',
                                                              'Explain the difference between import module '
                                                              'and from module import name.'],
                                               'syntax': 'import module_name loads a whole module; from '
                                                         'module_name import name imports one name directly; '
                                                         'import module_name as alias renames it locally. if '
                                                         '__name__ == "__main__": guards code that should '
                                                         'run only when the file is executed directly, not '
                                                         'when it is imported.',
                                               'real_world': 'Real applications split code across many '
                                                             'files, for example a database.py module with '
                                                             'connection helpers and a main.py script that '
                                                             'imports and uses them, so each file stays '
                                                             'focused and testable.',
                                               'common_mistake': 'Forgetting the if __name__ == "__main__": '
                                                                 'guard means script-only code, like a demo '
                                                                 'call, runs again every time the file is '
                                                                 'imported elsewhere, which can have '
                                                                 'unwanted side effects.',
                                               'best_practices': 'Keep each module focused on one '
                                                                 'responsibility, import only the names '
                                                                 'needed, and guard script-only code with if '
                                                                 '__name__ == "__main__": so the module is '
                                                                 'safe to import.',
                                               'note': 'Python caches an imported module in sys.modules '
                                                       'after its first import, so re-importing the same '
                                                       'module in the same process does not re-run its '
                                                       'top-level code.',
                                               'summary': 'A module is just a Python file; import brings its '
                                                          'names into another file. Use from...import for '
                                                          'individual names, import...as for a shorter '
                                                          'alias, and __name__ == "__main__" to separate '
                                                          'reusable code from script behavior.',
                                               'examples': [('Import from the standard library',
                                                             'import math\n'
                                                             'from math import sqrt as square_root\n'
                                                             '\n'
                                                             'print(math.pi)\n'
                                                             'print(square_root(16))',
                                                             '3.141592653589793\n4.0',
                                                             'import math gives access via a prefix, while '
                                                             'from...import...as brings one name in directly '
                                                             'under a local alias.'),
                                                            ('Create and import a custom module',
                                                             'import sys\n'
                                                             'import tempfile\n'
                                                             'import os\n'
                                                             'import shutil\n'
                                                             'import importlib\n'
                                                             '\n'
                                                             'temp_dir = tempfile.mkdtemp()\n'
                                                             'module_path = os.path.join(temp_dir, '
                                                             '"greetings.py")\n'
                                                             'with open(module_path, "w") as handle:\n'
                                                             '    handle.write("def greet(name):\\n    '
                                                             'return f\'Hello, {name}!\'\\n")\n'
                                                             '\n'
                                                             'sys.path.insert(0, temp_dir)\n'
                                                             'greetings = '
                                                             'importlib.import_module("greetings")\n'
                                                             'print(greetings.greet("Mina"))\n'
                                                             '\n'
                                                             'sys.path.pop(0)\n'
                                                             'del sys.modules["greetings"]\n'
                                                             'shutil.rmtree(temp_dir)',
                                                             'Hello, Mina!',
                                                             'A module is just a .py file; '
                                                             'importlib.import_module loads it dynamically '
                                                             'once its directory is on sys.path.'),
                                                            ('Use the __name__ guard',
                                                             'def describe_name():\n'
                                                             '    return f"This module\'s __name__ is '
                                                             '{__name__}"\n'
                                                             '\n'
                                                             'print(describe_name())\n'
                                                             '\n'
                                                             'if __name__ == "__main__":\n'
                                                             '    print("Running as the main script.")',
                                                             "This module's __name__ is __main__\n"
                                                             'Running as the main script.',
                                                             'When a file runs directly, Python sets its '
                                                             '__name__ to "__main__", so the guarded block '
                                                             'executes.')],
                                               'interviews': [('What is a Python module?',
                                                               'A module is a single .py file containing '
                                                               'reusable code such as functions, classes, or '
                                                               'variables.',
                                                               'Any Python file can be imported as a module '
                                                               'by another file, as long as it is importable '
                                                               'from the import path.'),
                                                              ('What is the difference between import module '
                                                               'and from module import name?',
                                                               'import module loads the whole module and '
                                                               'requires a module.name prefix; from module '
                                                               'import name brings that one name in '
                                                               'directly.',
                                                               'from math import sqrt lets you call sqrt() '
                                                               'directly, while import math requires '
                                                               'math.sqrt().'),
                                                              ('What does import module as alias do?',
                                                               'It imports the module under a shorter or '
                                                               'different local name.',
                                                               'For example, import numpy as np lets the '
                                                               'rest of the file refer to the module as np '
                                                               'instead of numpy.'),
                                                              ('What is the purpose of if __name__ == '
                                                               '"__main__":?',
                                                               'It guards code that should run only when the '
                                                               'file is executed directly, not when it is '
                                                               'imported.',
                                                               'When a file is imported, Python sets its '
                                                               "__name__ to the module's name instead of "
                                                               "'__main__', so the guarded block is "
                                                               'skipped.'),
                                                              ('What value does __name__ have when a script '
                                                               'is run directly?',
                                                               "'__main__'.",
                                                               "Python sets __name__ to '__main__' only for "
                                                               'the file that is executed directly, which is '
                                                               'how the guard distinguishes direct execution '
                                                               'from import.'),
                                                              ('What value does __name__ have when a file is '
                                                               'imported by another file?',
                                                               "The module's own name.",
                                                               'For a file named greetings.py, importing it '
                                                               "sets __name__ to 'greetings' inside that "
                                                               "file, not '__main__'."),
                                                              ('Where does Python look for modules during an '
                                                               'import?',
                                                               'It searches the directories listed in '
                                                               'sys.path, in order.',
                                                               'sys.path normally includes the current '
                                                               "script's directory, installed site-packages, "
                                                               'and any directories added at runtime.'),
                                                              ('What happens if the same module is imported '
                                                               'twice in one program?',
                                                               'Python reuses the cached module from '
                                                               'sys.modules instead of re-running its code.',
                                                               "This caching means a module's top-level "
                                                               'print statements or side effects run only '
                                                               'once per process, on the first import.'),
                                                              ('What is a Python package?',
                                                               'A directory of related modules, typically '
                                                               'marked with an __init__.py file.',
                                                               'A package lets you organize multiple modules '
                                                               'under one importable namespace, such as '
                                                               'package.module.'),
                                                              ('How can you import a module '
                                                               'programmatically, using a string for its '
                                                               'name?',
                                                               'Use importlib.import_module(name).',
                                                               'This is useful when the module name is '
                                                               'decided at runtime rather than written '
                                                               'literally in an import statement.'),
                                                              ('Why might forgetting the __main__ guard '
                                                               'cause a problem?',
                                                               'Script-only code, like a demo call, would '
                                                               'run again every time the file is imported '
                                                               'elsewhere.',
                                                               'That can trigger unwanted side effects, such '
                                                               'as printing output or performing an action '
                                                               'during an unrelated import.'),
                                                              ("Can you import just part of a module's "
                                                               'contents?',
                                                               'Yes, using from module import name for one '
                                                               'or more specific names.',
                                                               'from module import name1, name2 imports '
                                                               'exactly those names instead of the whole '
                                                               'module object.'),
                                                              ('What is the standard library?',
                                                               'The collection of modules that ship with '
                                                               'Python itself, such as math, os, and json.',
                                                               'Standard library modules do not need to be '
                                                               'installed separately; they are available as '
                                                               'soon as Python is installed.'),
                                                              ('Why should a module avoid unnecessary '
                                                               'import-time side effects?',
                                                               'Because those side effects run as soon as '
                                                               'the module is imported, even if the importer '
                                                               'only wanted one function from it.',
                                                               'Keeping import-time code minimal, such as '
                                                               'only defining functions and classes, makes a '
                                                               'module predictable and safe to reuse.'),
                                                              ('What is the benefit of splitting a program '
                                                               'into multiple modules?',
                                                               'Each file stays focused on one '
                                                               'responsibility and is easier to test and '
                                                               'reuse.',
                                                               'For example, keeping database helpers in one '
                                                               'module and command-line logic in another '
                                                               'makes each part independently '
                                                               'understandable.')],
                                               'exercises': [('Import a function with an alias',
                                                              'Import the sqrt function from the math module '
                                                              'under the alias root, then use it to print '
                                                              'the square root of 81.',
                                                              ['Use from...import...as to create the alias',
                                                               'Call the aliased function',
                                                               'Print only the numeric result'],
                                                              '9.0',
                                                              'from math import sqrt as root\n'
                                                              '\n'
                                                              'print(root(81))'),
                                                             ('Build and use a small custom module',
                                                              'Create a module file that defines a function '
                                                              'doubling a number, import it dynamically, and '
                                                              'print the result of doubling 21.',
                                                              ['Write the function to a temporary .py file',
                                                               'Import the module using importlib',
                                                               'Clean up the temporary module after use'],
                                                              '42',
                                                              'import sys\n'
                                                              'import tempfile\n'
                                                              'import os\n'
                                                              'import shutil\n'
                                                              'import importlib\n'
                                                              '\n'
                                                              'temp_dir = tempfile.mkdtemp()\n'
                                                              'module_path = os.path.join(temp_dir, '
                                                              '"mathy.py")\n'
                                                              'with open(module_path, "w") as handle:\n'
                                                              '    handle.write("def double(value):\\n    '
                                                              'return value * 2\\n")\n'
                                                              '\n'
                                                              'sys.path.insert(0, temp_dir)\n'
                                                              'mathy = importlib.import_module("mathy")\n'
                                                              'print(mathy.double(21))\n'
                                                              '\n'
                                                              'sys.path.pop(0)\n'
                                                              'del sys.modules["mathy"]\n'
                                                              'shutil.rmtree(temp_dir)'),
                                                             ('Guard script-only code',
                                                              'Write a function that returns a greeting, and '
                                                              "print a 'Running directly' message only when "
                                                              'the code executes as the main script, not '
                                                              'when it is imported.',
                                                              ['Define a reusable function',
                                                               "Use if __name__ == '__main__': to guard the "
                                                               'script-only print',
                                                               "Print the function's result unconditionally"],
                                                              'Module loaded successfully\nRunning directly',
                                                              'def make_greeting():\n'
                                                              '    return "Module loaded successfully"\n'
                                                              '\n'
                                                              'print(make_greeting())\n'
                                                              '\n'
                                                              'if __name__ == "__main__":\n'
                                                              '    print("Running directly")')],
                                               'mcqs': [('Which statement imports only the sqrt function '
                                                         'from the math module?',
                                                         '',
                                                         'from math import sqrt',
                                                         ['import math.sqrt',
                                                          'import sqrt from math',
                                                          'include math.sqrt'],
                                                         'from module import name brings exactly that name '
                                                         'into the current namespace.'),
                                                        ('What does import numpy as np do?',
                                                         '',
                                                         'Imports the numpy module under the local alias np',
                                                         ['Imports only the np function from numpy',
                                                          'Renames the numpy package on disk',
                                                          'Imports numpy and np separately'],
                                                         'The as clause only affects the local name used to '
                                                         'refer to the imported module.'),
                                                        ('What is the value of __name__ in the file that is '
                                                         'run directly from the command line?',
                                                         '',
                                                         "'__main__'",
                                                         ["The file's own name",
                                                          "'__init__'",
                                                          'An empty string'],
                                                         "Python sets __name__ to '__main__' specifically "
                                                         'for the script that is executed directly.'),
                                                        ('What is the value of __name__ in a module when it '
                                                         'is imported by another file?',
                                                         '',
                                                         "The module's own name",
                                                         ["'__main__'", "'__import__'", 'None'],
                                                         "Only the directly executed script gets '__main__'; "
                                                         "an imported module's __name__ is its module name."),
                                                        ('Where does Python search when resolving an import?',
                                                         '',
                                                         'The directories listed in sys.path',
                                                         ['Only the current working directory',
                                                          'Only the Python installation folder',
                                                          'Only environment variables'],
                                                         'sys.path is the ordered list of locations Python '
                                                         'checks when importing a module.'),
                                                        ('What happens when the same module is imported a '
                                                         'second time in one running program?',
                                                         '',
                                                         'The cached module from sys.modules is reused',
                                                         ["The module's file is re-read and re-executed",
                                                          'Python raises an ImportError',
                                                          'The module is silently ignored'],
                                                         'Python caches imported modules in sys.modules so '
                                                         "repeated imports do not re-run the module's "
                                                         'top-level code.'),
                                                        ('Which function imports a module when its name is '
                                                         'only known as a string at runtime?',
                                                         '',
                                                         'importlib.import_module(name)',
                                                         ['import(name)',
                                                          'module.load(name)',
                                                          'sys.import(name)'],
                                                         'importlib.import_module accepts a string and '
                                                         'returns the imported module object.'),
                                                        ("What is the purpose of a package's __init__.py "
                                                         'file?',
                                                         '',
                                                         'It marks a directory as an importable package',
                                                         ['It runs automatically every five minutes',
                                                          'It stores only configuration secrets',
                                                          'It replaces the need for any module files'],
                                                         '__init__.py identifies the directory as a package '
                                                         'and can also control what the package exposes.'),
                                                        ('What is a key risk of placing a demo print() call '
                                                         'at the top level of a reusable module without a '
                                                         '__main__ guard?',
                                                         '',
                                                         'The print runs every time the module is imported '
                                                         'elsewhere',
                                                         ['The print only runs once across all future Python '
                                                          'processes',
                                                          'Python refuses to import the module',
                                                          'The print is automatically removed on import'],
                                                         'Unguarded top-level code runs at import time, '
                                                         'regardless of whether the importer wanted that '
                                                         'side effect.'),
                                                        ('Which collection of modules ships with Python '
                                                         'itself and needs no separate installation?',
                                                         '',
                                                         'The standard library',
                                                         ['PyPI',
                                                          'site-packages only',
                                                          'Third-party packages'],
                                                         'The standard library, such as math, os, and json, '
                                                         'is bundled with the Python installation.')]},
            'standard-library-tour': {'title': 'The Standard Library Tour',
                                      'introduction': 'Python ships with a large standard library of '
                                                      'ready-to-use modules for common tasks, from math and '
                                                      'dates to file paths and randomness. This lesson tours '
                                                      'several frequently used modules so you can recognize '
                                                      'when to reach for the standard library instead of '
                                                      'writing something from scratch.',
                                      'definition': 'The standard library is the collection of modules '
                                                    'distributed with every Python installation, covering '
                                                    'common programming needs without requiring a separate '
                                                    'install.',
                                      'objectives': ['List several commonly used standard library modules '
                                                     'and what each is for.',
                                                     'Use the os and sys modules to inspect the running '
                                                     'environment.',
                                                     'Use the random and statistics modules for simple '
                                                     'randomness and summary statistics.',
                                                     'Explain when to prefer a standard library module over '
                                                     'writing custom code.'],
                                      'syntax': 'Import standard library modules the same way as any other '
                                                'module: import os, import sys, from random import choice, '
                                                'from statistics import mean.',
                                      'real_world': 'Real programs routinely use os.path for file locations, '
                                                    'sys.argv for command-line arguments, random for '
                                                    'sampling, and datetime for timestamps, instead of '
                                                    're-implementing these utilities.',
                                      'common_mistake': 'Writing custom code to solve a problem the standard '
                                                        'library already solves well (such as shuffling a '
                                                        'list or computing an average) adds unnecessary bugs '
                                                        'and maintenance cost.',
                                      'best_practices': 'Check the standard library before adding a '
                                                        'third-party dependency or writing custom utility '
                                                        'code; prefer well-tested built-in modules such as '
                                                        'os, sys, random, statistics, and collections.',
                                      'note': 'The Python documentation groups standard library modules by '
                                              'purpose, which makes it practical to discover a ready-made '
                                              'module before writing new code.',
                                      'summary': 'The standard library provides modules like os, sys, '
                                                 'random, and statistics for common tasks. Reach for these '
                                                 'first before writing custom utility code.',
                                      'examples': [('Inspect the Python version',
                                                    'import sys\n'
                                                    '\n'
                                                    'print(sys.version_info.major >= 3)\n'
                                                    'print(isinstance(sys.version_info.minor, int))',
                                                    'True\nTrue',
                                                    "sys.version_info exposes the running interpreter's "
                                                    'version as a structured, comparable tuple-like object.'),
                                                   ('Use random for reproducible sampling',
                                                    'import random\n'
                                                    '\n'
                                                    'random.seed(42)\n'
                                                    'numbers = [1, 2, 3, 4, 5]\n'
                                                    'print(random.choice(numbers))\n'
                                                    'print(random.sample(numbers, 2))',
                                                    '1\n[1, 3]',
                                                    'Seeding the generator makes the following random.choice '
                                                    'and random.sample calls reproducible for this '
                                                    'interpreter.'),
                                                   ('Use statistics for a quick summary',
                                                    'from statistics import mean, median\n'
                                                    '\n'
                                                    'scores = [72, 85, 90, 65, 88]\n'
                                                    'print(mean(scores))\n'
                                                    'print(median(scores))',
                                                    '80\n85',
                                                    'statistics.mean and statistics.median avoid writing '
                                                    'manual summation and sorting logic for common numeric '
                                                    'summaries.')],
                                      'interviews': [('What is the Python standard library?',
                                                      'The collection of modules bundled with every Python '
                                                      'installation for common tasks.',
                                                      'Modules like os, sys, random, json, and math are '
                                                      'available without installing anything extra via pip.'),
                                                     ('What does the os module provide?',
                                                      'Functions for interacting with the operating system, '
                                                      'such as file paths and environment variables.',
                                                      'os.path.join and os.environ are commonly used members '
                                                      'of the os module.'),
                                                     ('What does the sys module provide?',
                                                      'Access to interpreter-level information such as '
                                                      'command-line arguments and the Python version.',
                                                      'sys.argv holds command-line arguments and '
                                                      'sys.version_info reports the running Python version.'),
                                                     ('What does the random module provide?',
                                                      'Functions for generating pseudo-random numbers and '
                                                      'making random selections.',
                                                      'random.choice picks one item from a sequence, and '
                                                      'random.sample picks several distinct items.'),
                                                     ('What does random.seed(value) do?',
                                                      'It initializes the random number generator so '
                                                      'subsequent random calls are reproducible.',
                                                      'Using the same seed produces the same sequence of '
                                                      "'random' values, which is useful for testing and "
                                                      'demonstrations.'),
                                                     ('What does the statistics module provide?',
                                                      'Functions for basic numeric summaries such as mean, '
                                                      'median, and standard deviation.',
                                                      'statistics.mean and statistics.median avoid manually '
                                                      'writing summation and sorting logic.'),
                                                     ('When should you prefer a standard library module over '
                                                      'writing custom code?',
                                                      'When the standard library already solves the problem '
                                                      'reliably.',
                                                      'Reusing os.path.join instead of manually '
                                                      'concatenating path separators avoids subtle '
                                                      'cross-platform bugs.'),
                                                     ('Does using the standard library require a separate '
                                                      'installation step?',
                                                      'No, it ships with the Python interpreter itself.',
                                                      'Unlike third-party packages installed with pip, '
                                                      'standard library modules are available immediately '
                                                      'after installing Python.'),
                                                     ('What is the difference between the standard library '
                                                      'and PyPI packages?',
                                                      'The standard library ships with Python; PyPI packages '
                                                      'must be installed separately with pip.',
                                                      'A module like requests is a popular third-party '
                                                      'package from PyPI, not part of the standard library.'),
                                                     ('What does json.dumps do, as part of the standard '
                                                      'library?',
                                                      'It converts a Python object into a JSON-formatted '
                                                      'string.',
                                                      "json.dumps({'a': 1}) produces a JSON string, useful "
                                                      'for saving or sending structured data.'),
                                                     ('Why might a program check sys.version_info before '
                                                      'using a newer language feature?',
                                                      'To confirm the running Python version actually '
                                                      'supports that feature.',
                                                      'sys.version_info.major and .minor let code branch or '
                                                      'fail clearly on an unsupported Python version.'),
                                                     ('What is one risk of reinventing a standard library '
                                                      'utility yourself?',
                                                      'Your custom version may have bugs or edge cases the '
                                                      'well-tested standard library already handles.',
                                                      'For example, manually shuffling a list is more '
                                                      'error-prone than calling random.shuffle.'),
                                                     ('How would you quickly find the average of a list of '
                                                      'numbers using the standard library?',
                                                      'Call statistics.mean on the list.',
                                                      'statistics.mean([1, 2, 3]) returns 2, avoiding a '
                                                      'manual sum-divided-by-length calculation.'),
                                                     ('What does os.path.join handle for you automatically?',
                                                      'It inserts the correct path separator for the current '
                                                      'operating system.',
                                                      "This avoids hardcoding '/' or a backslash, which "
                                                      'would break on the other operating system.'),
                                                     ('Is the math module part of the standard library?',
                                                      'Yes, math is a standard library module providing '
                                                      'functions like sqrt and the constant pi.',
                                                      'math.sqrt and math.pi are available immediately after '
                                                      'installing Python, with no extra installation step.')],
                                      'exercises': [('List installed module names check',
                                                     'Write a function that checks whether a module name is '
                                                     'part of a given list of standard library modules and '
                                                     'prints a friendly message.',
                                                     ["Use an 'in' membership check against the provided "
                                                      'list',
                                                      'Call the function for both names',
                                                      'Print both results'],
                                                     'True\nFalse',
                                                     'def is_standard_library(name, known_modules):\n'
                                                     '    return name in known_modules\n'
                                                     '\n'
                                                     'STANDARD_MODULES = ["os", "sys", "random", '
                                                     '"statistics", "math", "json"]\n'
                                                     '\n'
                                                     'print(is_standard_library("os", STANDARD_MODULES))\n'
                                                     'print(is_standard_library("requests", '
                                                     'STANDARD_MODULES))'),
                                                    ('Summarize a list of numbers with statistics',
                                                     'Write a function that returns the mean and the maximum '
                                                     'of a list of numbers using the statistics and builtin '
                                                     'max functions, then print both values for a sample '
                                                     'list.',
                                                     ['Use statistics.mean for the average',
                                                      'Use the built-in max() for the maximum',
                                                      'Return both values as a tuple'],
                                                     '25\n40',
                                                     'from statistics import mean\n'
                                                     '\n'
                                                     'def summarize(values):\n'
                                                     '    return mean(values), max(values)\n'
                                                     '\n'
                                                     'average, highest = summarize([10, 20, 30, 40])\n'
                                                     'print(average)\n'
                                                     'print(highest)'),
                                                    ('Build a file path with os.path',
                                                     'Write a function that joins a directory and a filename '
                                                     'into one path using os.path.join, and print the '
                                                     'resulting path.',
                                                     ['Use os.path.join to combine the parts',
                                                      'Do not hardcode a path separator character',
                                                      'Print the joined path'],
                                                     'reports\\summary.txt',
                                                     'import os\n'
                                                     '\n'
                                                     'def build_path(directory, filename):\n'
                                                     '    return os.path.join(directory, filename)\n'
                                                     '\n'
                                                     'print(build_path("reports", "summary.txt"))')],
                                      'mcqs': [('Which of these modules ships with every Python '
                                                'installation?',
                                                '',
                                                'os',
                                                ['requests', 'numpy', 'flask'],
                                                'os is part of the standard library; the others are '
                                                'third-party packages installed separately.'),
                                               ('What does random.seed(value) guarantee?',
                                                '',
                                                'Reproducible output from later random calls',
                                                ['Faster random number generation',
                                                 'Cryptographically secure randomness',
                                                 'That random.choice never repeats a value'],
                                                "Seeding fixes the generator's internal state so the same "
                                                'sequence of pseudo-random values is produced each run.'),
                                               ('Which standard library module is best suited for computing '
                                                'an average of a list?',
                                                '',
                                                'statistics',
                                                ['os', 'sys', 'random'],
                                                'statistics.mean is designed specifically for this kind of '
                                                'numeric summary.'),
                                               ('What does sys.argv contain?',
                                                '',
                                                'The command-line arguments passed to the script',
                                                ["The script's file size",
                                                 'The operating system name',
                                                 'A list of all installed packages'],
                                                'sys.argv is a list where index 0 is the script name and '
                                                'later entries are the arguments passed on the command '
                                                'line.'),
                                               ('Why use os.path.join instead of manually concatenating a '
                                                'path?',
                                                '',
                                                'It automatically uses the correct separator for the current '
                                                'operating system',
                                                ['It is the only way to create a string in Python',
                                                 'It encrypts the path for security',
                                                 'It guarantees the file already exists'],
                                                'os.path.join avoids hardcoding an OS-specific path '
                                                'separator.'),
                                               ('Do standard library modules need to be installed with pip?',
                                                '',
                                                'No, they are bundled with the Python interpreter',
                                                ['Yes, always',
                                                 'Only on Windows',
                                                 'Only the os module needs installation'],
                                                'Standard library modules ship with Python itself, unlike '
                                                'third-party PyPI packages.'),
                                               ('Which function converts a Python dictionary into a JSON '
                                                'string?',
                                                '',
                                                'json.dumps',
                                                ['json.loads', 'os.dumps', 'sys.dumps'],
                                                'json.dumps serializes a Python object to a JSON-formatted '
                                                'string; json.loads does the reverse.'),
                                               ('What does sys.version_info.major represent?',
                                                '',
                                                "The running Python interpreter's major version number",
                                                ['The number of installed packages',
                                                 "The operating system's major version",
                                                 'The number of modules imported so far'],
                                                "sys.version_info exposes the interpreter's own version, "
                                                'such as 3 for Python 3.x.'),
                                               ('Which standard library function picks one random item from '
                                                'a list?',
                                                '',
                                                'random.choice',
                                                ['random.pick', 'statistics.choice', 'os.choice'],
                                                'random.choice selects one element from a non-empty sequence '
                                                'at random.'),
                                               ('What is a key benefit of using the standard library over '
                                                'writing custom utility code?',
                                                '',
                                                'It is already tested and avoids reimplementing common, '
                                                'error-prone logic',
                                                ['It always runs faster than any custom code',
                                                 'It never needs to be imported',
                                                 "It automatically updates your code's style"],
                                                'Standard library modules are widely tested, reducing the '
                                                'risk of subtle bugs compared to ad hoc implementations.')]},
            'packages-and-init-py': {'title': 'Packages and __init__.py',
                                     'introduction': 'A package groups related modules under one importable '
                                                     'directory. This lesson creates a small package with an '
                                                     '__init__.py file and imports from it, showing how '
                                                     'Python recognizes and loads a package.',
                                     'definition': 'A package is a directory containing an __init__.py file '
                                                   '(or being an implicit namespace package) along with one '
                                                   'or more module files, importable as dotted names such as '
                                                   'package.module.',
                                     'objectives': ['Create a package directory containing an __init__.py '
                                                    'file and module files.',
                                                    'Import a function from a module inside a package using '
                                                    'a dotted path.',
                                                    'Explain what code in __init__.py runs when the package '
                                                    'is imported.',
                                                    "Re-export a name from a submodule through the package's "
                                                    '__init__.py.'],
                                     'syntax': 'A package is a directory with __init__.py. Import a '
                                               'submodule with import package.module or from package import '
                                               'module, and import a specific name with from package.module '
                                               'import name.',
                                     'real_world': 'A web application might organize code into a package '
                                                   'like app.models, app.views, and app.utils, each a module '
                                                   'inside the app package, keeping related code grouped '
                                                   'together.',
                                     'common_mistake': 'Forgetting that __init__.py code runs once, at '
                                                       'import time, and assuming it is safe to put '
                                                       'expensive operations there without considering that '
                                                       'cost is paid by every importer.',
                                     'best_practices': 'Keep __init__.py small (often just re-exporting key '
                                                       'names), group related modules into one package '
                                                       'directory, and avoid heavy computation at package '
                                                       'import time.',
                                     'note': 'Since Python 3.3, a directory without __init__.py can still '
                                             'work as an implicit namespace package, but an explicit '
                                             '__init__.py remains the clearer, more common approach for a '
                                             'regular package.',
                                     'summary': 'A package is a directory of modules, usually marked by '
                                                '__init__.py. Import from it with dotted paths, and keep '
                                                '__init__.py lightweight, optionally re-exporting key names.',
                                     'examples': [('Create a package with two modules and import from it',
                                                   'import os\n'
                                                   'import sys\n'
                                                   'import shutil\n'
                                                   'import tempfile\n'
                                                   'import importlib\n'
                                                   '\n'
                                                   'package_root = tempfile.mkdtemp()\n'
                                                   'package_dir = os.path.join(package_root, "shapes")\n'
                                                   'os.makedirs(package_dir)\n'
                                                   '\n'
                                                   'with open(os.path.join(package_dir, "__init__.py"), "w") '
                                                   'as handle:\n'
                                                   '    handle.write("")\n'
                                                   '\n'
                                                   'with open(os.path.join(package_dir, "circle.py"), "w") '
                                                   'as handle:\n'
                                                   '    handle.write("def area(radius):\\n    return 3.14159 '
                                                   '* radius * radius\\n")\n'
                                                   '\n'
                                                   'sys.path.insert(0, package_root)\n'
                                                   'circle = importlib.import_module("shapes.circle")\n'
                                                   'print(round(circle.area(2), 2))\n'
                                                   '\n'
                                                   'sys.path.pop(0)\n'
                                                   'del sys.modules["shapes.circle"]\n'
                                                   'del sys.modules["shapes"]\n'
                                                   'shutil.rmtree(package_root)',
                                                   '12.57',
                                                   'A module file inside a package directory is imported '
                                                   "with the dotted package.module path, once the package's "
                                                   'parent directory is on sys.path.'),
                                                  ('Re-export a name through __init__.py',
                                                   'import os\n'
                                                   'import sys\n'
                                                   'import shutil\n'
                                                   'import tempfile\n'
                                                   'import importlib\n'
                                                   '\n'
                                                   'package_root = tempfile.mkdtemp()\n'
                                                   'package_dir = os.path.join(package_root, "toolkit")\n'
                                                   'os.makedirs(package_dir)\n'
                                                   '\n'
                                                   'with open(os.path.join(package_dir, "helpers.py"), "w") '
                                                   'as handle:\n'
                                                   '    handle.write("def shout(text):\\n    return '
                                                   'text.upper() + \'!\'\\n")\n'
                                                   '\n'
                                                   'with open(os.path.join(package_dir, "__init__.py"), "w") '
                                                   'as handle:\n'
                                                   '    handle.write("from .helpers import shout\\n")\n'
                                                   '\n'
                                                   'sys.path.insert(0, package_root)\n'
                                                   'toolkit = importlib.import_module("toolkit")\n'
                                                   'print(toolkit.shout("hello"))\n'
                                                   '\n'
                                                   'sys.path.pop(0)\n'
                                                   'del sys.modules["toolkit.helpers"]\n'
                                                   'del sys.modules["toolkit"]\n'
                                                   'shutil.rmtree(package_root)',
                                                   'HELLO!',
                                                   'Re-exporting shout in __init__.py lets callers use '
                                                   'toolkit.shout directly, instead of '
                                                   'toolkit.helpers.shout.'),
                                                  ('Confirm __init__.py runs only once',
                                                   'import os\n'
                                                   'import sys\n'
                                                   'import shutil\n'
                                                   'import tempfile\n'
                                                   'import importlib\n'
                                                   '\n'
                                                   'package_root = tempfile.mkdtemp()\n'
                                                   'package_dir = os.path.join(package_root, "startup")\n'
                                                   'os.makedirs(package_dir)\n'
                                                   '\n'
                                                   'with open(os.path.join(package_dir, "__init__.py"), "w") '
                                                   'as handle:\n'
                                                   '    handle.write("print(\'startup package '
                                                   'initialized\')\\n")\n'
                                                   '\n'
                                                   'sys.path.insert(0, package_root)\n'
                                                   'importlib.import_module("startup")\n'
                                                   'importlib.import_module("startup")\n'
                                                   '\n'
                                                   'sys.path.pop(0)\n'
                                                   'del sys.modules["startup"]\n'
                                                   'shutil.rmtree(package_root)',
                                                   'startup package initialized',
                                                   'The second import_module call reuses the cached package '
                                                   "from sys.modules, so __init__.py's print only ran "
                                                   'once.')],
                                     'interviews': [('What is a Python package?',
                                                     'A directory containing related modules, typically '
                                                     'marked with __init__.py.',
                                                     'A package lets related modules be imported under one '
                                                     'dotted namespace, such as package.module.'),
                                                    ('What is the role of __init__.py?',
                                                     'It marks a directory as a regular package and runs '
                                                     'when the package is first imported.',
                                                     '__init__.py can be empty or can re-export names from '
                                                     'submodules for a more convenient import path.'),
                                                    ('How do you import a specific submodule from a package?',
                                                     'Use a dotted path, such as import package.module or '
                                                     'from package import module.',
                                                     'from package.module import name imports one specific '
                                                     'name from that submodule directly.'),
                                                    ('What is a namespace package?',
                                                     'An implicit package formed from a directory without an '
                                                     '__init__.py file.',
                                                     'Namespace packages let multiple distributed '
                                                     'directories contribute to the same package name, which '
                                                     'regular packages cannot do as directly.'),
                                                    ('Why might __init__.py re-export a class from a '
                                                     'submodule?',
                                                     'To give users a shorter, more convenient import path.',
                                                     'from .core import Config in __init__.py lets callers '
                                                     'write from package import Config instead of from '
                                                     'package.core import Config.'),
                                                    ("When does __init__.py's code run?",
                                                     'The first time the package is imported in a process.',
                                                     'Subsequent imports reuse the cached package object '
                                                     'from sys.modules without re-running __init__.py.'),
                                                    ('What happens if you import the same package twice '
                                                     'without removing it from sys.modules?',
                                                     'The second import returns the already-cached package '
                                                     'object.',
                                                     'This means any module-level side effects in '
                                                     '__init__.py, like printing a message, only happen '
                                                     'once.'),
                                                    ('Can a package contain other packages (subpackages)?',
                                                     'Yes, a package can contain nested package directories, '
                                                     'each with its own __init__.py.',
                                                     'For example, app.models and app.views could each be '
                                                     'their own subpackage inside a larger app package.'),
                                                    ('What is the difference between a module and a package?',
                                                     'A module is a single file; a package is a directory '
                                                     'that can contain multiple modules.',
                                                     'Both are imported with import statements, but a '
                                                     'package can group many related modules under one '
                                                     'namespace.'),
                                                    ('Why keep __init__.py lightweight?',
                                                     'Because its code runs for every importer, so expensive '
                                                     'operations there slow down anyone who imports the '
                                                     'package.',
                                                     'Heavy computation in __init__.py is paid by every '
                                                     'single import, even if the importer only needs one '
                                                     'small piece of functionality.'),
                                                    ('What is a relative import inside a package?',
                                                     'An import written relative to the current package, '
                                                     'such as from .core import Config.',
                                                     'The leading dot refers to the current package, which '
                                                     'only works for modules that are part of a package, not '
                                                     'for standalone scripts.'),
                                                    ('Does a package need an __init__.py in modern Python?',
                                                     'Not strictly, due to namespace packages, but an '
                                                     'explicit __init__.py is still the common, clear '
                                                     'approach.',
                                                     'An explicit __init__.py avoids namespace-package '
                                                     'ambiguity and is the conventional choice for most '
                                                     'regular packages.'),
                                                    ('What identifies the mathkit.add_module import path?',
                                                     'It imports the add_module submodule that lives inside '
                                                     'the mathkit package.',
                                                     'The dot in mathkit.add_module separates the package '
                                                     'name from its submodule name.'),
                                                    ("Can a package's __init__.py import from multiple "
                                                     'submodules to build a public API?',
                                                     'Yes, that is a common pattern.',
                                                     'Re-exporting several names in __init__.py creates a '
                                                     'curated public API, so callers do not need to know the '
                                                     'internal submodule structure.'),
                                                    ('What happens to a class defined in a submodule once it '
                                                     'is re-exported from __init__.py?',
                                                     'It becomes accessible directly from the package name, '
                                                     'in addition to its original submodule path.',
                                                     'Both package.Config and package.core.Config refer to '
                                                     'the exact same class object after a from .core import '
                                                     'Config re-export.')],
                                     'exercises': [('Build a two-module package and use both',
                                                    'Create a package with two submodules, one with an add '
                                                    'function and one with a subtract function, then import '
                                                    'both using dotted paths and print both results.',
                                                    ['Create __init__.py for the package',
                                                     'Import each submodule using a dotted path',
                                                     'Print the result of calling each function'],
                                                    '9\n7',
                                                    'import os\n'
                                                    'import sys\n'
                                                    'import shutil\n'
                                                    'import tempfile\n'
                                                    'import importlib\n'
                                                    '\n'
                                                    'package_root = tempfile.mkdtemp()\n'
                                                    'package_dir = os.path.join(package_root, "mathkit")\n'
                                                    'os.makedirs(package_dir)\n'
                                                    '\n'
                                                    'with open(os.path.join(package_dir, "__init__.py"), '
                                                    '"w") as handle:\n'
                                                    '    handle.write("")\n'
                                                    'with open(os.path.join(package_dir, "add_module.py"), '
                                                    '"w") as handle:\n'
                                                    '    handle.write("def add(a, b):\\n    return a + '
                                                    'b\\n")\n'
                                                    'with open(os.path.join(package_dir, '
                                                    '"subtract_module.py"), "w") as handle:\n'
                                                    '    handle.write("def subtract(a, b):\\n    return a - '
                                                    'b\\n")\n'
                                                    '\n'
                                                    'sys.path.insert(0, package_root)\n'
                                                    'add_module = '
                                                    'importlib.import_module("mathkit.add_module")\n'
                                                    'subtract_module = '
                                                    'importlib.import_module("mathkit.subtract_module")\n'
                                                    '\n'
                                                    'print(add_module.add(4, 5))\n'
                                                    'print(subtract_module.subtract(10, 3))\n'
                                                    '\n'
                                                    'sys.path.pop(0)\n'
                                                    'del sys.modules["mathkit.add_module"]\n'
                                                    'del sys.modules["mathkit.subtract_module"]\n'
                                                    'del sys.modules["mathkit"]\n'
                                                    'shutil.rmtree(package_root)'),
                                                   ('Re-export a class via __init__.py',
                                                    'Create a package whose __init__.py re-exports a Config '
                                                    'class defined in a submodule, then import the class '
                                                    'directly from the package.',
                                                    ['Define the class in a submodule',
                                                     'Re-export it in __init__.py with a from...import',
                                                     'Import and use the class directly from the package'],
                                                    'production',
                                                    'import os\n'
                                                    'import sys\n'
                                                    'import shutil\n'
                                                    'import tempfile\n'
                                                    'import importlib\n'
                                                    '\n'
                                                    'package_root = tempfile.mkdtemp()\n'
                                                    'package_dir = os.path.join(package_root, "settings")\n'
                                                    'os.makedirs(package_dir)\n'
                                                    '\n'
                                                    'with open(os.path.join(package_dir, "core.py"), "w") as '
                                                    'handle:\n'
                                                    '    handle.write("class Config:\\n    def '
                                                    '__init__(self, name):\\n        self.name = name\\n")\n'
                                                    'with open(os.path.join(package_dir, "__init__.py"), '
                                                    '"w") as handle:\n'
                                                    '    handle.write("from .core import Config\\n")\n'
                                                    '\n'
                                                    'sys.path.insert(0, package_root)\n'
                                                    'settings = importlib.import_module("settings")\n'
                                                    'config = settings.Config("production")\n'
                                                    'print(config.name)\n'
                                                    '\n'
                                                    'sys.path.pop(0)\n'
                                                    'del sys.modules["settings.core"]\n'
                                                    'del sys.modules["settings"]\n'
                                                    'shutil.rmtree(package_root)'),
                                                   ("Confirm a package's __init__ runs once",
                                                    'Create a package whose __init__.py increments a '
                                                    'module-level counter, import it twice without deleting '
                                                    'it from sys.modules, and print the counter plus whether '
                                                    'both imports returned the same object.',
                                                    ['Use a module-level counter variable inside __init__.py',
                                                     'Import the package twice without deleting it from '
                                                     'sys.modules',
                                                     "Print the counter's value and an identity check"],
                                                    '1\nTrue',
                                                    'import os\n'
                                                    'import sys\n'
                                                    'import shutil\n'
                                                    'import tempfile\n'
                                                    'import importlib\n'
                                                    '\n'
                                                    'package_root = tempfile.mkdtemp()\n'
                                                    'package_dir = os.path.join(package_root, '
                                                    '"singleton_pkg")\n'
                                                    'os.makedirs(package_dir)\n'
                                                    '\n'
                                                    'with open(os.path.join(package_dir, "__init__.py"), '
                                                    '"w") as handle:\n'
                                                    '    handle.write("counter = 0\\ncounter += 1\\n")\n'
                                                    '\n'
                                                    'sys.path.insert(0, package_root)\n'
                                                    'first = importlib.import_module("singleton_pkg")\n'
                                                    'second = importlib.import_module("singleton_pkg")\n'
                                                    'print(first.counter)\n'
                                                    'print(first is second)\n'
                                                    '\n'
                                                    'sys.path.pop(0)\n'
                                                    'del sys.modules["singleton_pkg"]\n'
                                                    'shutil.rmtree(package_root)')],
                                     'mcqs': [('What file traditionally marks a directory as a Python '
                                               'package?',
                                               '',
                                               '__init__.py',
                                               ['package.json', 'setup.cfg', 'requirements.txt'],
                                               '__init__.py is the conventional marker file for a regular '
                                               'Python package.'),
                                              ("What does from .core import Config do inside a package's "
                                               '__init__.py?',
                                               '',
                                               'Imports the Config class from the core submodule into the '
                                               "package's namespace",
                                               ['Deletes the Config class from core.py',
                                                'Renames core.py to Config.py',
                                                'Creates a new package called core'],
                                               'A relative import inside __init__.py re-exports a name from '
                                               'a submodule for convenient access.'),
                                              ('What is a namespace package?',
                                               '',
                                               'An implicit package formed from a directory without an '
                                               '__init__.py file',
                                               ['A package that can only contain one module',
                                                "A package reserved for Python's internal use",
                                                'A package that cannot be imported'],
                                               'Since Python 3.3, a directory without __init__.py can still '
                                               'function as an implicit namespace package.'),
                                              ("When does a package's __init__.py code execute?",
                                               '',
                                               'The first time the package is imported in a running process',
                                               ['Every time any of its submodules is used',
                                                'Only when the package is uninstalled',
                                                'Only when explicitly called as a function'],
                                               'Python caches imported packages in sys.modules, so '
                                               '__init__.py runs only on the first import.'),
                                              ('What does import package.module do?',
                                               '',
                                               'Imports the module submodule that lives inside package',
                                               ['Imports package and renames it to module',
                                                'Creates a new file named module',
                                                'Imports only the functions starting with an underscore'],
                                               'The dotted path package.module identifies a submodule nested '
                                               'inside the package directory.'),
                                              ('Why keep __init__.py lightweight?',
                                               '',
                                               'Because its code cost is paid by every importer of the '
                                               'package',
                                               ['Because Python limits __init__.py to five lines',
                                                'Because __init__.py cannot contain import statements',
                                                'Because only compiled code is allowed there'],
                                               'Heavy computation inside __init__.py slows down every import '
                                               'of that package, even partial ones.'),
                                              ("What is a relative import's leading dot used for?",
                                               '',
                                               'Referring to the current package when importing a sibling '
                                               'module',
                                               ['Marking a private variable',
                                                'Indicating a floating-point number',
                                                'Escaping a string literal'],
                                               'A leading dot in from .core import Config means core is a '
                                               'sibling module within the same package.'),
                                              ('Can a package contain other packages?',
                                               '',
                                               'Yes, these are called subpackages',
                                               ['No, packages can only contain modules, never other packages',
                                                'Only the standard library can have subpackages',
                                                'Only if they share the same __init__.py file'],
                                               'A package directory can contain nested package directories, '
                                               'each with its own __init__.py, forming subpackages.'),
                                              ('What is the main structural difference between a module and '
                                               'a package?',
                                               '',
                                               'A module is a single file; a package is a directory that can '
                                               'hold multiple modules',
                                               ['A package can only ever hold exactly one module',
                                                'A module can contain other modules but a package cannot',
                                                'There is no structural difference'],
                                               'A package groups multiple related module files under one '
                                               'importable directory.'),
                                              ('If toolkit/__init__.py contains a re-export of shout, how '
                                               'can a caller use shout after importing toolkit?',
                                               '',
                                               'As toolkit.shout(...), directly from the package',
                                               ['Only as toolkit.helpers.shout(...)',
                                                'It cannot be used; re-exports are not supported',
                                                'Only inside the helpers module itself'],
                                               'Re-exporting shout in __init__.py makes it accessible '
                                               'directly from the package namespace, in addition to its '
                                               'original submodule path.')]},
            'relative-vs-absolute-imports': {'title': 'Relative vs. Absolute Imports',
                                             'introduction': 'Python supports two styles for importing a '
                                                             'module that lives inside a package: absolute '
                                                             'imports naming the full path from the '
                                                             'top-level package, and relative imports naming '
                                                             "a path relative to the current module's "
                                                             'location. This lesson contrasts both styles '
                                                             'and when to use each.',
                                             'definition': 'An absolute import names a module by its full '
                                                           'path from a top-level package (for example, '
                                                           'package.sub.module); a relative import names a '
                                                           "module relative to the current module's position "
                                                           'using leading dots (for example, from . import '
                                                           'module).',
                                             'objectives': ["Write an absolute import naming a module's full "
                                                            'package path.',
                                                            'Write a relative import using one or more '
                                                            'leading dots.',
                                                            'Explain what each leading dot in a relative '
                                                            'import means.',
                                                            'Decide when an absolute import is clearer than '
                                                            'a relative one.'],
                                             'syntax': 'Absolute: from package.sub import module. Relative: '
                                                       'from . import module (same package) or from .. '
                                                       'import module (parent package); from .sibling import '
                                                       'name imports a name from a sibling module in the '
                                                       'same package.',
                                             'real_world': 'Within a large application package, internal '
                                                           'modules often use relative imports to reference '
                                                           'siblings, while external code importing the '
                                                           'package typically uses an absolute import of the '
                                                           "package's public name.",
                                             'common_mistake': 'Using a relative import (with a leading dot) '
                                                               'in a file that is run directly as a script, '
                                                               'rather than imported as part of a package, '
                                                               'raises an ImportError because a standalone '
                                                               'script has no enclosing package.',
                                             'best_practices': 'Use absolute imports for clarity at a '
                                                               "package's public boundary, and relative "
                                                               'imports for internal references between '
                                                               'sibling modules within the same package, '
                                                               'keeping both consistent within a project.',
                                             'note': 'A single dot (.) in a relative import refers to the '
                                                     'current package; two dots (..) refer to the parent '
                                                     'package, and so on for each additional dot.',
                                             'summary': "Absolute imports spell out a module's full path "
                                                        'from the top-level package; relative imports use '
                                                        'leading dots relative to the current module. '
                                                        'Relative imports only work inside a package, not in '
                                                        'a standalone script.',
                                             'examples': [('Absolute import of a submodule',
                                                           'import os\n'
                                                           'import sys\n'
                                                           'import shutil\n'
                                                           'import tempfile\n'
                                                           'import importlib\n'
                                                           '\n'
                                                           'package_root = tempfile.mkdtemp()\n'
                                                           'package_dir = os.path.join(package_root, '
                                                           '"store")\n'
                                                           'os.makedirs(package_dir)\n'
                                                           'with open(os.path.join(package_dir, '
                                                           '"__init__.py"), "w") as handle:\n'
                                                           '    handle.write("")\n'
                                                           'with open(os.path.join(package_dir, '
                                                           '"inventory.py"), "w") as handle:\n'
                                                           '    handle.write("def count_items(items):\\n    '
                                                           'return len(items)\\n")\n'
                                                           '\n'
                                                           'sys.path.insert(0, package_root)\n'
                                                           'inventory = '
                                                           'importlib.import_module("store.inventory")\n'
                                                           'print(inventory.count_items(["pen", "pencil", '
                                                           '"eraser"]))\n'
                                                           '\n'
                                                           'sys.path.pop(0)\n'
                                                           'del sys.modules["store.inventory"]\n'
                                                           'del sys.modules["store"]\n'
                                                           'shutil.rmtree(package_root)',
                                                           '3',
                                                           'store.inventory is an absolute dotted path '
                                                           "naming the module's full location from the "
                                                           'top-level package.'),
                                                          ('Relative import between sibling modules',
                                                           'import os\n'
                                                           'import sys\n'
                                                           'import shutil\n'
                                                           'import tempfile\n'
                                                           'import importlib\n'
                                                           '\n'
                                                           'package_root = tempfile.mkdtemp()\n'
                                                           'package_dir = os.path.join(package_root, '
                                                           '"orders")\n'
                                                           'os.makedirs(package_dir)\n'
                                                           'with open(os.path.join(package_dir, '
                                                           '"__init__.py"), "w") as handle:\n'
                                                           '    handle.write("")\n'
                                                           'with open(os.path.join(package_dir, '
                                                           '"pricing.py"), "w") as handle:\n'
                                                           '    handle.write("TAX_RATE = 0.1\\n")\n'
                                                           'with open(os.path.join(package_dir, '
                                                           '"checkout.py"), "w") as handle:\n'
                                                           '    handle.write(\n'
                                                           '        "from .pricing import TAX_RATE\\n\\n"\n'
                                                           '        "def total_with_tax(subtotal):\\n"\n'
                                                           '        "    return subtotal + subtotal * '
                                                           'TAX_RATE\\n"\n'
                                                           '    )\n'
                                                           '\n'
                                                           'sys.path.insert(0, package_root)\n'
                                                           'checkout = '
                                                           'importlib.import_module("orders.checkout")\n'
                                                           'print(round(checkout.total_with_tax(100), 2))\n'
                                                           '\n'
                                                           'sys.path.pop(0)\n'
                                                           'del sys.modules["orders.checkout"]\n'
                                                           'del sys.modules["orders.pricing"]\n'
                                                           'del sys.modules["orders"]\n'
                                                           'shutil.rmtree(package_root)',
                                                           '110.0',
                                                           'checkout.py uses from .pricing import TAX_RATE, '
                                                           'a relative import resolved against its own '
                                                           'package, orders.'),
                                                          ('A relative import needs a package context',
                                                           'import subprocess\n'
                                                           'import sys\n'
                                                           'import tempfile\n'
                                                           'import os\n'
                                                           '\n'
                                                           'temp_dir = tempfile.mkdtemp()\n'
                                                           'script_path = os.path.join(temp_dir, '
                                                           '"standalone.py")\n'
                                                           'with open(script_path, "w") as handle:\n'
                                                           '    handle.write("from . import helper\\n")\n'
                                                           '\n'
                                                           'result = subprocess.run([sys.executable, "-I", '
                                                           'script_path], capture_output=True, text=True, '
                                                           'timeout=5)\n'
                                                           'print(result.returncode != 0)\n'
                                                           '\n'
                                                           'os.remove(script_path)\n'
                                                           'os.rmdir(temp_dir)',
                                                           'True',
                                                           'Running a standalone script containing a '
                                                           'relative import fails, since a directly executed '
                                                           'script has no enclosing package.')],
                                             'interviews': [('What is an absolute import?',
                                                             "An import that names a module's full path "
                                                             'starting from a top-level package.',
                                                             'from package.sub import module is an absolute '
                                                             'import, independent of where the importing '
                                                             'file is located.'),
                                                            ('What is a relative import?',
                                                             'An import that names a module relative to the '
                                                             "current module's location using leading dots.",
                                                             'from . import module refers to a sibling '
                                                             'module in the same package as the current '
                                                             'file.'),
                                                            ('What does a single leading dot mean in a '
                                                             'relative import?',
                                                             'It refers to the current package.',
                                                             'from . import helper imports helper from the '
                                                             'same package as the importing module.'),
                                                            ('What does a double leading dot mean in a '
                                                             'relative import?',
                                                             'It refers to the parent package, one level up.',
                                                             'from .. import shared imports shared from the '
                                                             "package that contains the current module's "
                                                             'package.'),
                                                            ('Why does a relative import fail when a file is '
                                                             'run directly as a standalone script?',
                                                             'Because a directly run script has no enclosing '
                                                             'package context for the dot to resolve '
                                                             'against.',
                                                             'Relative imports require __package__ to be '
                                                             'set, which only happens when the file is '
                                                             'imported as part of a package, not executed '
                                                             'directly.'),
                                                            ('When is an absolute import usually clearer?',
                                                             "At a package's public boundary, where the full "
                                                             'path communicates exactly what is being '
                                                             'imported.',
                                                             'External code importing a library typically '
                                                             'uses its absolute, documented import path '
                                                             'rather than an internal relative one.'),
                                                            ('When are relative imports commonly preferred?',
                                                             'For internal references between sibling '
                                                             'modules within the same package.',
                                                             'Relative imports keep internal package '
                                                             'structure flexible if the whole package is '
                                                             'ever renamed or relocated.'),
                                                            ('Can you mix absolute and relative imports in '
                                                             'the same project?',
                                                             'Yes, many projects use absolute imports '
                                                             'externally and relative imports internally.',
                                                             'Consistency within one file or package is more '
                                                             'important than choosing only one style '
                                                             'globally.'),
                                                            ('What happens if you try a relative import in a '
                                                             'plain script with no enclosing package?',
                                                             'Python raises an ImportError because there is '
                                                             'no parent package to resolve the relative '
                                                             'import against.',
                                                             "The error typically reads 'attempted relative "
                                                             "import with no known parent package'."),
                                                            ("Does an absolute import's path depend on the "
                                                             "current file's location?",
                                                             "No, an absolute import's path is always "
                                                             'resolved from the top-level package, not the '
                                                             "importing file's location.",
                                                             'This is the key difference from a relative '
                                                             'import, which does depend on where the '
                                                             'importing file sits in the package.'),
                                                            ('What is __package__ used for?',
                                                             'It tells Python which package a relative '
                                                             'import should be resolved relative to.',
                                                             'Python sets __package__ automatically when a '
                                                             'module is imported as part of a package.'),
                                                            ('Can an absolute import reach into a deeply '
                                                             'nested subpackage?',
                                                             'Yes, by chaining dotted names, such as '
                                                             'app.models.user.',
                                                             'Each dot in an absolute import traverses one '
                                                             'level of package nesting from the top-level '
                                                             'package name.'),
                                                            ('Is a relative import like from .pricing import '
                                                             'TAX_RATE common inside a package?',
                                                             'Yes, this is a typical relative import '
                                                             'referencing a sibling module.',
                                                             'The leading dot before pricing marks it as '
                                                             'relative to the current package, rather than '
                                                             'an absolute dotted path.'),
                                                            ('What is one downside of overusing deeply '
                                                             'nested relative imports (many dots)?',
                                                             'They can become hard to read and easy to break '
                                                             'when files are moved.',
                                                             'Long chains of dots make it harder to see at a '
                                                             'glance which package is actually being '
                                                             'referenced.'),
                                                            ("If a module's full absolute path is "
                                                             'mathapp.utils, what is an equivalent relative '
                                                             'import from a sibling module in mathapp?',
                                                             'from . import utils',
                                                             'Since both modules live directly inside '
                                                             'mathapp, a single leading dot resolves to that '
                                                             'same package.')],
                                             'exercises': [('Write an absolute import',
                                                            'Create a package with a nested utils module '
                                                            'containing a square function, then import it '
                                                            'using an absolute dotted path and print the '
                                                            'result for 5.',
                                                            ['Use an absolute import naming the full package '
                                                             'path',
                                                             'Call the imported function with 5',
                                                             'Print only the numeric result'],
                                                            '25',
                                                            'import os\n'
                                                            'import sys\n'
                                                            'import shutil\n'
                                                            'import tempfile\n'
                                                            'import importlib\n'
                                                            '\n'
                                                            'package_root = tempfile.mkdtemp()\n'
                                                            'package_dir = os.path.join(package_root, '
                                                            '"mathapp")\n'
                                                            'os.makedirs(package_dir)\n'
                                                            'with open(os.path.join(package_dir, '
                                                            '"__init__.py"), "w") as handle:\n'
                                                            '    handle.write("")\n'
                                                            'with open(os.path.join(package_dir, '
                                                            '"utils.py"), "w") as handle:\n'
                                                            '    handle.write("def square(value):\\n    '
                                                            'return value * value\\n")\n'
                                                            '\n'
                                                            'sys.path.insert(0, package_root)\n'
                                                            'utils = '
                                                            'importlib.import_module("mathapp.utils")\n'
                                                            'print(utils.square(5))\n'
                                                            '\n'
                                                            'sys.path.pop(0)\n'
                                                            'del sys.modules["mathapp.utils"]\n'
                                                            'del sys.modules["mathapp"]\n'
                                                            'shutil.rmtree(package_root)'),
                                                           ('Use a relative import between two submodules',
                                                            'Create a package with a constants module '
                                                            'defining a greeting prefix and a messages '
                                                            'module that uses a relative import to build and '
                                                            'return a greeting, then print the greeting.',
                                                            ['Define the constant in one submodule',
                                                             'Use a relative import in the other submodule '
                                                             'to access it',
                                                             'Print the final greeting string'],
                                                            'Hello, Asha!',
                                                            'import os\n'
                                                            'import sys\n'
                                                            'import shutil\n'
                                                            'import tempfile\n'
                                                            'import importlib\n'
                                                            '\n'
                                                            'package_root = tempfile.mkdtemp()\n'
                                                            'package_dir = os.path.join(package_root, '
                                                            '"greetings")\n'
                                                            'os.makedirs(package_dir)\n'
                                                            'with open(os.path.join(package_dir, '
                                                            '"__init__.py"), "w") as handle:\n'
                                                            '    handle.write("")\n'
                                                            'with open(os.path.join(package_dir, '
                                                            '"constants.py"), "w") as handle:\n'
                                                            '    handle.write("PREFIX = \'Hello\'\\n")\n'
                                                            'with open(os.path.join(package_dir, '
                                                            '"messages.py"), "w") as handle:\n'
                                                            '    handle.write(\n'
                                                            '        "from .constants import PREFIX\\n\\n"\n'
                                                            '        "def build_greeting(name):\\n"\n'
                                                            '        "    return f\'{PREFIX}, {name}!\'\\n"\n'
                                                            '    )\n'
                                                            '\n'
                                                            'sys.path.insert(0, package_root)\n'
                                                            'messages = '
                                                            'importlib.import_module("greetings.messages")\n'
                                                            'print(messages.build_greeting("Asha"))\n'
                                                            '\n'
                                                            'sys.path.pop(0)\n'
                                                            'del sys.modules["greetings.messages"]\n'
                                                            'del sys.modules["greetings.constants"]\n'
                                                            'del sys.modules["greetings"]\n'
                                                            'shutil.rmtree(package_root)'),
                                                           ('Detect that a relative import needs a package',
                                                            'Write a standalone script file containing a '
                                                            'relative import, run it directly as a script '
                                                            'with a subprocess, and print whether it failed '
                                                            'as expected.',
                                                            ['Write the script to a temporary file',
                                                             'Run it directly (not as part of a package)',
                                                             'Print True if it failed with a nonzero exit '
                                                             'code'],
                                                            'True',
                                                            'import subprocess\n'
                                                            'import sys\n'
                                                            'import tempfile\n'
                                                            'import os\n'
                                                            '\n'
                                                            'temp_dir = tempfile.mkdtemp()\n'
                                                            'script_path = os.path.join(temp_dir, '
                                                            '"lonely_script.py")\n'
                                                            'with open(script_path, "w") as handle:\n'
                                                            '    handle.write("from . import sibling\\n")\n'
                                                            '\n'
                                                            'result = subprocess.run([sys.executable, "-I", '
                                                            'script_path], capture_output=True, text=True, '
                                                            'timeout=5)\n'
                                                            'print(result.returncode != 0)\n'
                                                            '\n'
                                                            'os.remove(script_path)\n'
                                                            'os.rmdir(temp_dir)')],
                                             'mcqs': [('What does from . import helper mean?',
                                                       '',
                                                       'Import helper from the current package',
                                                       ['Import helper from the Python standard library',
                                                        'Import helper from the parent directory on disk',
                                                        "Import a module named '.'"],
                                                       'A single leading dot in a relative import refers to '
                                                       'the current package.'),
                                                      ('What does from .. import shared mean?',
                                                       '',
                                                       'Import shared from the parent package, one level up',
                                                       ['Import shared twice',
                                                        'Import shared from the current package',
                                                        'This is invalid syntax in Python'],
                                                       'Each additional leading dot in a relative import '
                                                       'moves one package level higher.'),
                                                      ('Why can a relative import fail when a script is run '
                                                       'directly?',
                                                       '',
                                                       'A directly executed script has no enclosing package '
                                                       'for the dot to resolve against',
                                                       ['Relative imports are always disabled by default',
                                                        'Python only allows relative imports in Jupyter '
                                                        'notebooks',
                                                        'The script must be renamed to __init__.py first'],
                                                       'Relative imports rely on package context '
                                                       '(__package__), which a standalone script execution '
                                                       'does not have.'),
                                                      ("Which import style names a module's full path from "
                                                       'the top-level package?',
                                                       '',
                                                       'Absolute import',
                                                       ['Relative import', 'Wildcard import', 'Lazy import'],
                                                       'An absolute import spells out the complete dotted '
                                                       'path from the top-level package name.'),
                                                      ('Where are relative imports typically most useful?',
                                                       '',
                                                       'Between sibling modules inside the same package',
                                                       ['In standalone top-level scripts only',
                                                        'Only in test files',
                                                        'Only for importing third-party packages'],
                                                       'Relative imports are designed for referencing '
                                                       'sibling or parent modules within the same package.'),
                                                      ('What determines how a relative import resolves?',
                                                       '',
                                                       "The importing module's __package__ attribute",
                                                       ["The operating system's PATH variable",
                                                        'The name of the virtual environment',
                                                        'The Python version number alone'],
                                                       "Python uses the module's __package__ to figure out "
                                                       "what a relative import's dots refer to."),
                                                      ('Is a relative import written with a leading dot '
                                                       'before the module name?',
                                                       '',
                                                       'Yes',
                                                       ['No, relative imports never use dots',
                                                        'Only for packages named core',
                                                        'Only in Python 2'],
                                                       'The leading dot is exactly what marks an import as '
                                                       'relative rather than absolute.'),
                                                      ('Which style is usually clearer for external code '
                                                       'using a published package?',
                                                       '',
                                                       'Absolute import',
                                                       ['Relative import',
                                                        'Star import (from pkg import *)',
                                                        'Dynamic import only'],
                                                       'External code typically imports a published package '
                                                       'using its full, documented absolute path.'),
                                                      ('What is a realistic risk of long relative import '
                                                       'chains with many dots?',
                                                       '',
                                                       'Reduced readability about which package is actually '
                                                       'referenced',
                                                       ['Automatic syntax errors on every Python version',
                                                        'Guaranteed circular imports',
                                                        "Disabling of the package's __init__.py"],
                                                       'Many leading dots can make it harder to quickly tell '
                                                       'which package level is being referenced.'),
                                                      ('Can absolute and relative imports be used together '
                                                       'in the same project?',
                                                       '',
                                                       'Yes, many projects mix both styles for different '
                                                       'purposes',
                                                       ['No, Python forbids mixing them',
                                                        'Only in Python 2, not Python 3',
                                                        'Only if the project has no subpackages'],
                                                       "It is common to use absolute imports for a package's "
                                                       'public interface and relative imports internally.')]},
            'namespace-packages-and-module-design': {'title': 'Namespace Packages and Module Design',
                                                     'introduction': 'This lesson introduces namespace '
                                                                     'packages, a directory-based package '
                                                                     'that needs no __init__.py, and closes '
                                                                     'the Modules and Packages module with '
                                                                     'practical guidance on how to design '
                                                                     'modules that stay easy to import and '
                                                                     'maintain.',
                                                     'definition': 'A namespace package is an implicit '
                                                                   'package formed from one or more '
                                                                   'directories without an __init__.py file, '
                                                                   'allowing Python to treat them as a '
                                                                   'single logical package even if their '
                                                                   'contents are spread across multiple '
                                                                   'locations.',
                                                     'objectives': ['Create a namespace package directory '
                                                                    'without an __init__.py and import from '
                                                                    'it.',
                                                                    'Explain how a namespace package differs '
                                                                    'from a regular package.',
                                                                    'Apply module design guidelines such as '
                                                                    'narrow responsibility and predictable '
                                                                    'naming.',
                                                                    'Identify signs that a module should be '
                                                                    'split into smaller modules.'],
                                                     'syntax': 'A directory containing module files but no '
                                                               '__init__.py can still be imported as a '
                                                               'package in Python 3.3+, as long as it is '
                                                               'discoverable on sys.path; Python creates an '
                                                               'implicit namespace package for it.',
                                                     'real_world': 'Large organizations sometimes split one '
                                                                   "logical package's code across multiple "
                                                                   'separately installed distributions; '
                                                                   'namespace packages let all of them '
                                                                   'appear under one shared top-level '
                                                                   'package name.',
                                                     'common_mistake': 'Assuming every importable directory '
                                                                       'needs an __init__.py; forgetting '
                                                                       'that Python 3.3+ supports namespace '
                                                                       'packages can lead to unnecessary '
                                                                       'empty __init__.py files or confusion '
                                                                       'about why an import still works '
                                                                       'without one.',
                                                     'best_practices': 'Prefer regular packages with an '
                                                                       'explicit __init__.py for most '
                                                                       'projects, since they are clearer and '
                                                                       'more predictable; reserve namespace '
                                                                       'packages for cases that genuinely '
                                                                       'need to split a package across '
                                                                       'multiple directories or '
                                                                       'distributions, and keep each module '
                                                                       'focused on one responsibility.',
                                                     'note': 'Even without an __init__.py, Python still '
                                                             'requires the directory to be discoverable '
                                                             'through sys.path for its namespace package to '
                                                             'be importable.',
                                                     'summary': 'A namespace package is an implicit package '
                                                                'formed without __init__.py, available since '
                                                                'Python 3.3. Most projects should still '
                                                                'prefer regular packages for clarity, '
                                                                'reserving namespace packages for cases that '
                                                                'truly need to span multiple directories, '
                                                                'and should keep each module focused on a '
                                                                'single responsibility.',
                                                     'examples': [('Import from a namespace package (no '
                                                                   '__init__.py)',
                                                                   'import os\n'
                                                                   'import sys\n'
                                                                   'import shutil\n'
                                                                   'import tempfile\n'
                                                                   'import importlib\n'
                                                                   '\n'
                                                                   'package_root = tempfile.mkdtemp()\n'
                                                                   'package_dir = os.path.join(package_root, '
                                                                   '"metrics")\n'
                                                                   'os.makedirs(package_dir)\n'
                                                                   'with open(os.path.join(package_dir, '
                                                                   '"counters.py"), "w") as handle:\n'
                                                                   '    handle.write("def '
                                                                   'increment(value):\\n    return value + '
                                                                   '1\\n")\n'
                                                                   '\n'
                                                                   'sys.path.insert(0, package_root)\n'
                                                                   'counters = '
                                                                   'importlib.import_module("metrics.counters")\n'
                                                                   'print(counters.increment(9))\n'
                                                                   '\n'
                                                                   'sys.path.pop(0)\n'
                                                                   'del sys.modules["metrics.counters"]\n'
                                                                   'del sys.modules["metrics"]\n'
                                                                   'shutil.rmtree(package_root)',
                                                                   '10',
                                                                   'The metrics directory has no '
                                                                   '__init__.py, yet Python still imports '
                                                                   'metrics.counters as an implicit '
                                                                   'namespace package.'),
                                                                  ("Inspect a namespace package's attributes",
                                                                   'import os\n'
                                                                   'import sys\n'
                                                                   'import shutil\n'
                                                                   'import tempfile\n'
                                                                   'import importlib\n'
                                                                   '\n'
                                                                   'package_root = tempfile.mkdtemp()\n'
                                                                   'package_dir = os.path.join(package_root, '
                                                                   '"reporting")\n'
                                                                   'os.makedirs(package_dir)\n'
                                                                   'with open(os.path.join(package_dir, '
                                                                   '"builder.py"), "w") as handle:\n'
                                                                   '    handle.write("def '
                                                                   "build(title):\\n    return f'Report: "
                                                                   '{title}\'\\n")\n'
                                                                   '\n'
                                                                   'sys.path.insert(0, package_root)\n'
                                                                   'reporting = '
                                                                   'importlib.import_module("reporting")\n'
                                                                   'print(hasattr(reporting, "__path__"))\n'
                                                                   'print(getattr(reporting, "__file__", '
                                                                   'None) is None)\n'
                                                                   '\n'
                                                                   'sys.path.pop(0)\n'
                                                                   'del sys.modules["reporting"]\n'
                                                                   'shutil.rmtree(package_root)',
                                                                   'True\nTrue',
                                                                   'A namespace package still exposes '
                                                                   '__path__ listing its contributing '
                                                                   'directories, but has no single __file__ '
                                                                   'since it has no __init__.py.'),
                                                                  ('Keep modules focused on one '
                                                                   'responsibility',
                                                                   'def calculate_subtotal(prices):\n'
                                                                   '    return sum(prices)\n'
                                                                   '\n'
                                                                   'def apply_discount(subtotal, '
                                                                   'discount_percent):\n'
                                                                   '    return subtotal * (1 - '
                                                                   'discount_percent / 100)\n'
                                                                   '\n'
                                                                   'prices = [19.99, 5.49, 12.00]\n'
                                                                   'subtotal = calculate_subtotal(prices)\n'
                                                                   'final_total = apply_discount(subtotal, '
                                                                   '10)\n'
                                                                   'print(round(subtotal, 2))\n'
                                                                   'print(round(final_total, 2))',
                                                                   '37.48\n33.73',
                                                                   'Separating subtotal calculation from '
                                                                   'discount logic keeps each function '
                                                                   'focused on one responsibility, making '
                                                                   'both easier to test independently.')],
                                                     'interviews': [('What is a namespace package?',
                                                                     'An implicit package formed from a '
                                                                     'directory with no __init__.py file.',
                                                                     'Introduced in Python 3.3, namespace '
                                                                     'packages let Python treat a plain '
                                                                     'directory of modules as an importable '
                                                                     'package.'),
                                                                    ('Since which Python version are '
                                                                     'namespace packages supported?',
                                                                     'Python 3.3.',
                                                                     'Before 3.3, every package required an '
                                                                     'explicit __init__.py file to be '
                                                                     'importable.'),
                                                                    ('What is one use case for namespace '
                                                                     'packages?',
                                                                     "Splitting one logical package's "
                                                                     'contents across multiple separately '
                                                                     'distributed directories.',
                                                                     'Multiple installed distributions can '
                                                                     'each contribute modules under the same '
                                                                     'shared top-level package name.'),
                                                                    ('Do most everyday projects need '
                                                                     'namespace packages?',
                                                                     'No, most projects are better served by '
                                                                     'regular packages with an explicit '
                                                                     '__init__.py.',
                                                                     'Namespace packages solve a specific '
                                                                     'multi-distribution problem; a single '
                                                                     'project rarely needs that complexity.'),
                                                                    ('What must still be true for a '
                                                                     'namespace package directory to be '
                                                                     'importable?',
                                                                     'It must be discoverable on sys.path.',
                                                                     'Python still needs to find the '
                                                                     'directory through sys.path, even '
                                                                     'without an __init__.py marking it '
                                                                     'explicitly.'),
                                                                    ("What does a namespace package's "
                                                                     '__path__ attribute represent?',
                                                                     'The locations Python searched to '
                                                                     'assemble the namespace package.',
                                                                     'Because a namespace package can span '
                                                                     'multiple directories, its __path__ '
                                                                     'reflects all contributing locations, '
                                                                     'not just one.'),
                                                                    ('Why should modules be kept focused on '
                                                                     'one responsibility?',
                                                                     'Focused modules are easier to test, '
                                                                     'understand, and reuse independently.',
                                                                     'A module mixing many unrelated '
                                                                     'responsibilities becomes harder to '
                                                                     'navigate and more likely to need '
                                                                     'unrelated changes together.'),
                                                                    ('What is a sign that a module has grown '
                                                                     'too large?',
                                                                     'It covers multiple unrelated '
                                                                     'responsibilities or is hard to '
                                                                     'navigate and test as a whole.',
                                                                     'Splitting such a module into smaller, '
                                                                     'focused modules usually makes the '
                                                                     'codebase easier to maintain.'),
                                                                    ('What is the simplest way to decide '
                                                                     'between a namespace package and a '
                                                                     'regular package?',
                                                                     'Default to a regular package with '
                                                                     '__init__.py unless you specifically '
                                                                     'need to span multiple distributions.',
                                                                     'Regular packages are more explicit and '
                                                                     'predictable for the common case of one '
                                                                     'project with one source tree.'),
                                                                    ('Can a namespace package contain '
                                                                     'subpackages that are regular packages?',
                                                                     'Yes, namespace and regular packages '
                                                                     'can be mixed within a project.',
                                                                     'A top-level namespace package can '
                                                                     'still contain ordinary subpackages '
                                                                     'that do have their own __init__.py.'),
                                                                    ('What is one risk of overusing many '
                                                                     'small modules?',
                                                                     'Excessive fragmentation can make it '
                                                                     'harder to see how pieces relate, '
                                                                     'adding navigation overhead.',
                                                                     'Good module design balances focus (not '
                                                                     'too much in one module) against '
                                                                     'fragmentation (not scattering one idea '
                                                                     'across too many tiny files).'),
                                                                    ('How would you check whether a '
                                                                     'directory contains an __init__.py '
                                                                     'file?',
                                                                     'Use os.path.exists on the expected '
                                                                     '__init__.py path.',
                                                                     'os.path.exists(os.path.join(directory, '
                                                                     "'__init__.py')) returns False if the "
                                                                     'regular-package marker file is '
                                                                     'absent.'),
                                                                    ('If two separately installed '
                                                                     'distributions both contribute modules '
                                                                     'to the same namespace package name, '
                                                                     'what happens?',
                                                                     "Python's import system merges them so "
                                                                     'both sets of modules are importable '
                                                                     'under that shared name.',
                                                                     'This is the primary scenario namespace '
                                                                     'packages were designed to support.'),
                                                                    ('Does an empty __init__.py behave '
                                                                     'differently from no __init__.py at '
                                                                     'all, for basic importing?',
                                                                     'For basic importing, both let '
                                                                     'submodules be imported, but only the '
                                                                     'no-__init__.py case creates a '
                                                                     'namespace package.',
                                                                     'An empty __init__.py still makes the '
                                                                     'directory a regular package; omitting '
                                                                     'it entirely makes it a namespace '
                                                                     'package instead.'),
                                                                    ('What is a practical takeaway for '
                                                                     'designing new packages today?',
                                                                     'Prefer explicit regular packages for '
                                                                     'clarity, and reserve namespace '
                                                                     'packages for genuine '
                                                                     'multi-distribution needs.',
                                                                     'Clarity and predictability usually '
                                                                     'matter more than the flexibility '
                                                                     'namespace packages provide for typical '
                                                                     'single-project codebases.')],
                                                     'exercises': [('Import from a namespace package '
                                                                    'directory',
                                                                    'Create a directory with a single module '
                                                                    'file but no __init__.py, import the '
                                                                    'module using a dotted namespace-package '
                                                                    'path, and print the result of calling '
                                                                    'its function.',
                                                                    ['Do not create an __init__.py file',
                                                                     'Add the parent directory to sys.path',
                                                                     'Import the module using importlib and '
                                                                     'call its function'],
                                                                    '42',
                                                                    'import os\n'
                                                                    'import sys\n'
                                                                    'import shutil\n'
                                                                    'import tempfile\n'
                                                                    'import importlib\n'
                                                                    '\n'
                                                                    'package_root = tempfile.mkdtemp()\n'
                                                                    'package_dir = '
                                                                    'os.path.join(package_root, '
                                                                    '"analytics")\n'
                                                                    'os.makedirs(package_dir)\n'
                                                                    'with open(os.path.join(package_dir, '
                                                                    '"stats.py"), "w") as handle:\n'
                                                                    '    handle.write("def '
                                                                    'double(value):\\n    return value * '
                                                                    '2\\n")\n'
                                                                    '\n'
                                                                    'sys.path.insert(0, package_root)\n'
                                                                    'stats = '
                                                                    'importlib.import_module("analytics.stats")\n'
                                                                    'print(stats.double(21))\n'
                                                                    '\n'
                                                                    'sys.path.pop(0)\n'
                                                                    'del sys.modules["analytics.stats"]\n'
                                                                    'del sys.modules["analytics"]\n'
                                                                    'shutil.rmtree(package_root)'),
                                                                   ('Refactor one large function into two '
                                                                    'focused functions',
                                                                    'Rewrite a single function that both '
                                                                    'validates and formats a username into '
                                                                    'two smaller functions, one for '
                                                                    'validation and one for formatting, then '
                                                                    'combine their results and print the '
                                                                    'final formatted username.',
                                                                    ['Write a separate validation function '
                                                                     'returning True or False',
                                                                     'Write a separate formatting function',
                                                                     'Combine both functions and print the '
                                                                     'final result only if valid'],
                                                                    'asha99',
                                                                    'def is_valid_username(name):\n'
                                                                    '    return name.isalnum() and len(name) '
                                                                    '>= 3\n'
                                                                    '\n'
                                                                    'def format_username(name):\n'
                                                                    '    return name.lower()\n'
                                                                    '\n'
                                                                    'username = "Asha99"\n'
                                                                    'if is_valid_username(username):\n'
                                                                    '    print(format_username(username))\n'
                                                                    'else:\n'
                                                                    '    print("Invalid username")'),
                                                                   ('Detect a namespace package has no '
                                                                    '__init__.py file on disk',
                                                                    'Create a namespace package directory, '
                                                                    'import it, and print whether an '
                                                                    '__init__.py file exists inside that '
                                                                    'directory on disk.',
                                                                    ['Do not create __init__.py',
                                                                     'Import the directory as a namespace '
                                                                     'package',
                                                                     'Print whether os.path.exists finds an '
                                                                     '__init__.py file there'],
                                                                    'False',
                                                                    'import os\n'
                                                                    'import sys\n'
                                                                    'import shutil\n'
                                                                    'import tempfile\n'
                                                                    'import importlib\n'
                                                                    '\n'
                                                                    'package_root = tempfile.mkdtemp()\n'
                                                                    'package_dir = '
                                                                    'os.path.join(package_root, '
                                                                    '"plain_pkg")\n'
                                                                    'os.makedirs(package_dir)\n'
                                                                    'with open(os.path.join(package_dir, '
                                                                    '"tool.py"), "w") as handle:\n'
                                                                    '    handle.write("def ping():\\n    '
                                                                    'return \'pong\'\\n")\n'
                                                                    '\n'
                                                                    'sys.path.insert(0, package_root)\n'
                                                                    'plain_pkg = '
                                                                    'importlib.import_module("plain_pkg")\n'
                                                                    'init_path = os.path.join(package_dir, '
                                                                    '"__init__.py")\n'
                                                                    'print(os.path.exists(init_path))\n'
                                                                    '\n'
                                                                    'sys.path.pop(0)\n'
                                                                    'del sys.modules["plain_pkg"]\n'
                                                                    'shutil.rmtree(package_root)')],
                                                     'mcqs': [('What distinguishes a namespace package from '
                                                               'a regular package?',
                                                               '',
                                                               'A namespace package has no __init__.py file',
                                                               ['A namespace package cannot contain '
                                                                'functions',
                                                                'A namespace package must be a single file',
                                                                'A namespace package requires a special file '
                                                                'extension'],
                                                               'Namespace packages are implicit packages '
                                                               'formed from directories without an '
                                                               '__init__.py.'),
                                                              ('Since which Python version have namespace '
                                                               'packages been supported?',
                                                               '',
                                                               '3.3',
                                                               ['2.7', '3.0', '3.10'],
                                                               'PEP 420, implemented in Python 3.3, '
                                                               'introduced implicit namespace packages.'),
                                                              ('What is a common use case for namespace '
                                                               'packages?',
                                                               '',
                                                               'Spreading one logical package across '
                                                               'multiple separately distributed directories',
                                                               ['Making a package run faster',
                                                                'Preventing a package from ever being '
                                                                'imported twice',
                                                                'Encrypting module source code'],
                                                               'Namespace packages let multiple '
                                                               'distributions contribute modules under one '
                                                               'shared package name.'),
                                                              ('Should most everyday projects prefer '
                                                               'namespace packages over regular packages?',
                                                               '',
                                                               'No, regular packages with __init__.py are '
                                                               'usually clearer for a single project',
                                                               ['Yes, namespace packages are always faster',
                                                                'Yes, namespace packages are required in '
                                                                'Python 3',
                                                                'No, namespace packages were removed in '
                                                                'recent Python versions'],
                                                               'Namespace packages solve a specific '
                                                               'multi-distribution need; a single project '
                                                               'rarely requires that complexity.'),
                                                              ('What must be true for a namespace package to '
                                                               'be importable?',
                                                               '',
                                                               'Its directory must be discoverable on '
                                                               'sys.path',
                                                               ['It must contain a setup.py file',
                                                                'It must be inside the Python installation '
                                                                'folder',
                                                                'It must contain at least one class '
                                                                'definition'],
                                                               "Python's import system still needs to locate "
                                                               'the directory via sys.path, with or without '
                                                               'an __init__.py.'),
                                                              ('What is one sign that a module should be '
                                                               'split into smaller modules?',
                                                               '',
                                                               'It covers multiple unrelated '
                                                               'responsibilities and is hard to navigate',
                                                               ['It has fewer than 10 lines of code',
                                                                'It contains any import statement',
                                                                'It is imported more than once'],
                                                               'A module mixing unrelated responsibilities '
                                                               'is harder to test, understand, and reuse '
                                                               'than smaller, focused modules.'),
                                                              ('What attribute helps identify where a '
                                                               "namespace package's contents were found?",
                                                               '',
                                                               '__path__',
                                                               ['__file__', '__name__', '__doc__'],
                                                               "A namespace package's __path__ reflects the "
                                                               '(possibly multiple) locations contributing '
                                                               'to it.'),
                                                              ('Does an empty __init__.py create a namespace '
                                                               'package?',
                                                               '',
                                                               'No, it creates a regular package',
                                                               ['Yes, any empty file creates a namespace '
                                                                'package',
                                                                'Only on Windows',
                                                                'Only if the file is named differently'],
                                                               'The defining feature of a namespace package '
                                                               'is the absence of __init__.py, not an empty '
                                                               'one.'),
                                                              ('What is a practical default when designing a '
                                                               'new package today?',
                                                               '',
                                                               'Use an explicit regular package with '
                                                               '__init__.py unless multi-distribution '
                                                               'support is specifically needed',
                                                               ['Always use namespace packages for every '
                                                                'project',
                                                                'Avoid packages entirely and use only single '
                                                                'modules',
                                                                'Always nest every module inside __init__.py '
                                                                'itself'],
                                                               'Regular packages are more explicit and '
                                                               'predictable for the typical single-project '
                                                               'case.'),
                                                              ('What is a risk of splitting code into too '
                                                               'many very small modules?',
                                                               '',
                                                               'Excess fragmentation can make it harder to '
                                                               'see how the pieces relate',
                                                               ['Python refuses to import more than ten '
                                                                'modules',
                                                                'It always causes circular imports',
                                                                'It disables relative imports project-wide'],
                                                               'Good module design balances focus against '
                                                               'excessive fragmentation, which adds '
                                                               'navigation overhead.')]}}}
