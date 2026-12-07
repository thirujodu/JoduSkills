"""Module #13: Exception Handling. 5 topics, authored and subprocess-verified."""

MODULE = {'slug': 'exception-handling',
 'title': 'Exception Handling',
 'description': 'Catch, handle, and raise exceptions so programs fail predictably and recover gracefully.',
 'number': 13,
 'tier': 'INTERMEDIATE',
 'topics': {'handling-exceptions': {'title': 'Handling Exceptions',
                                    'introduction': 'Programs sometimes receive unexpected input or '
                                                    'encounter a failure while running. This lesson uses '
                                                    'try/except to catch a specific runtime exception, keeps '
                                                    'the program running, and introduces raising a custom '
                                                    'exception for a condition the caller should handle.',
                                    'definition': 'An exception is an object Python creates to represent an '
                                                  'error detected while a program is running; try/except is '
                                                  'the control-flow construct used to catch and respond to '
                                                  'it.',
                                    'objectives': ['Explain the difference between a syntax error and a '
                                                   'runtime exception.',
                                                   'Use try/except to catch a specific exception and keep a '
                                                   'program running.',
                                                   'Use else and finally to control success-path and cleanup '
                                                   'behavior.',
                                                   'Define and raise a custom exception with a descriptive '
                                                   'message.'],
                                    'syntax': 'A try block is followed by one or more except clauses naming '
                                              'the exception type to catch. except ValueError as exc binds '
                                              'the exception instance to exc. An else clause runs only if '
                                              'try succeeds; finally always runs. raise '
                                              "ValueError('message') signals a new exception.",
                                    'real_world': 'Exception handling keeps programs responsive when a '
                                                  'function receives unexpected input, a file is missing, or '
                                                  'a network call fails, instead of crashing the whole '
                                                  'script.',
                                    'common_mistake': 'A bare except: clause catches every exception, '
                                                      'including ones that signal real bugs, and can hide '
                                                      'mistakes instead of handling one specific, expected '
                                                      'failure.',
                                    'best_practices': 'Catch the most specific exception type you expect, '
                                                      'keep try blocks small so it is clear which statement '
                                                      'can fail, use finally (or a context manager) to '
                                                      'release resources, and reserve custom exception '
                                                      'classes for conditions the caller should handle '
                                                      'distinctly.',
                                    'note': 'A Python exception propagates up the call stack until a '
                                            'matching except block handles it or the program terminates and '
                                            'prints a traceback.',
                                    'summary': 'try/except lets a program recover from an expected failure. '
                                               'Catch the most specific exception type, use finally for '
                                               'guaranteed cleanup, and raise a custom exception only for a '
                                               'condition the caller should handle distinctly.',
                                    'examples': [('Catch a specific exception',
                                                  'def safe_divide(numerator, denominator):\n'
                                                  '    try:\n'
                                                  '        return numerator / denominator\n'
                                                  '    except ZeroDivisionError:\n'
                                                  '        return None\n'
                                                  '\n'
                                                  'print(safe_divide(10, 2))\n'
                                                  'print(safe_divide(10, 0))',
                                                  '5.0\nNone',
                                                  'except ZeroDivisionError catches only that specific error '
                                                  'and returns None instead of crashing.'),
                                                 ('Use else and finally',
                                                  'def read_config(value):\n'
                                                  '    try:\n'
                                                  '        number = int(value)\n'
                                                  '    except ValueError:\n'
                                                  '        print("Invalid number")\n'
                                                  '    else:\n'
                                                  '        print(f"Parsed {number}")\n'
                                                  '    finally:\n'
                                                  '        print("Done")\n'
                                                  '\n'
                                                  'read_config("42")\n'
                                                  'read_config("abc")',
                                                  'Parsed 42\nDone\nInvalid number\nDone',
                                                  'else runs only when try succeeds, while finally always '
                                                  'runs after either branch completes.'),
                                                 ('Raise a custom exception',
                                                  'class InsufficientFundsError(Exception):\n'
                                                  '    pass\n'
                                                  '\n'
                                                  'def withdraw(balance, amount):\n'
                                                  '    if amount > balance:\n'
                                                  '        raise InsufficientFundsError(f"Cannot withdraw '
                                                  '{amount} from balance {balance}")\n'
                                                  '    return balance - amount\n'
                                                  '\n'
                                                  'try:\n'
                                                  '    withdraw(50, 75)\n'
                                                  'except InsufficientFundsError as exc:\n'
                                                  '    print(f"Blocked: {exc}")',
                                                  'Blocked: Cannot withdraw 75 from balance 50',
                                                  'A custom exception class communicates a specific failure '
                                                  'reason that callers can catch distinctly.')],
                                    'interviews': [('What is the difference between a syntax error and an '
                                                    'exception?',
                                                    'A syntax error means the code cannot be parsed; an '
                                                    'exception occurs while valid code is running.',
                                                    'Python reports syntax errors before execution begins, '
                                                    'while runtime exceptions such as ZeroDivisionError '
                                                    'happen only once the interpreter starts executing a '
                                                    'statement.'),
                                                   ('What does a try/except block do?',
                                                    'It runs code that might fail and recovers if a named '
                                                    'exception occurs.',
                                                    'The except clause only runs when the exception type '
                                                    'raised inside try matches the type, or a parent type, '
                                                    'named in except.'),
                                                   ('When does the else clause of a try statement run?',
                                                    'It runs only when the try block completes without '
                                                    'raising an exception.',
                                                    'Code in else should depend on the try block succeeding; '
                                                    'it keeps success-path logic separate from the '
                                                    'error-handling branch.'),
                                                   ('When does a finally block run?',
                                                    'It always runs, whether or not an exception occurred.',
                                                    'finally is commonly used to release a resource such as '
                                                    'a file handle or a network connection regardless of '
                                                    'success or failure.'),
                                                   ('Why is a bare except: discouraged?',
                                                    'It catches every exception, including ones that '
                                                    'indicate real bugs.',
                                                    'Catching a specific exception type such as ValueError '
                                                    'keeps unrelated bugs, like a typo causing a NameError, '
                                                    'visible instead of silently hidden.'),
                                                   ('How do you catch more than one exception type in one '
                                                    'clause?',
                                                    'List the types in a tuple after except.',
                                                    'For example, except (ValueError, TypeError) as exc '
                                                    'handles either exception with the same block and binds '
                                                    'the instance to exc.'),
                                                   ("What does raise ValueError('bad input') do?",
                                                    'It creates and raises a ValueError carrying that '
                                                    'message.',
                                                    'The call stack unwinds until a matching except clause '
                                                    'handles it, or the program stops and prints a '
                                                    'traceback.'),
                                                   ('How do you define a custom exception type?',
                                                    'Create a class that inherits from Exception or one of '
                                                    'its subclasses.',
                                                    'A dedicated subclass, such as '
                                                    'InsufficientFundsError(Exception), lets calling code '
                                                    'catch that specific failure distinctly from built-in '
                                                    'exceptions.'),
                                                   ('What happens if no except clause matches the raised '
                                                    'exception?',
                                                    'The exception propagates up the call stack unhandled.',
                                                    'If it reaches the top of the program unhandled, Python '
                                                    'terminates execution and prints a traceback describing '
                                                    'the failure.'),
                                                   ('Can an except block access the exception instance?',
                                                    'Yes, using the as keyword.',
                                                    'except ValueError as exc binds exc to the exception '
                                                    'object, so its message is available via str(exc).'),
                                                   ('What exception does dividing by zero raise?',
                                                    'ZeroDivisionError.',
                                                    'Catching ZeroDivisionError specifically lets a program '
                                                    'recover from that one condition without masking '
                                                    'unrelated errors.'),
                                                   ('What exception does converting an invalid string to int '
                                                    'raise?',
                                                    'ValueError.',
                                                    "int('abc') raises ValueError because the string does "
                                                    'not represent a valid integer literal.'),
                                                   ('Why should except clauses be ordered from specific to '
                                                    'general?',
                                                    'Python checks except clauses in order and uses the '
                                                    'first type match.',
                                                    'A general exception type placed first would intercept '
                                                    'errors meant for a more specific, later except clause, '
                                                    'so specific types must come first.'),
                                                   ('What is exception propagation?',
                                                    'It is an exception passing up through each enclosing '
                                                    'function call until it is handled.',
                                                    'Each calling function sees the exception unless it is '
                                                    'caught earlier, which is why an unhandled exception in '
                                                    "a deep call can surface at the program's top level."),
                                                   ('Should every exception be caught and suppressed?',
                                                    'No; only exceptions the program can meaningfully '
                                                    'recover from should be caught.',
                                                    'Suppressing an unexpected exception can hide a bug; '
                                                    'catching only the expected, specific failure keeps the '
                                                    "rest of the program's error signals intact.")],
                                    'exercises': [('Validate a numeric input',
                                                   'Write a function that converts a string to an integer '
                                                   'and returns None with a printed message if the string is '
                                                   'not a valid integer.',
                                                   ['Use try/except around the conversion',
                                                    'Catch ValueError specifically',
                                                    'Return None when conversion fails',
                                                    'Print a message that reports the invalid value'],
                                                   '25\nInvalid integer: twenty\nNone',
                                                   'def to_integer(value):\n'
                                                   '    try:\n'
                                                   '        return int(value)\n'
                                                   '    except ValueError:\n'
                                                   '        print(f"Invalid integer: {value}")\n'
                                                   '        return None\n'
                                                   '\n'
                                                   'print(to_integer("25"))\n'
                                                   'print(to_integer("twenty"))'),
                                                  ('Guard a file read with cleanup',
                                                   'Write a function that attempts to open a file that does '
                                                   'not exist, prints a clear message when it is missing, '
                                                   'and always prints a closing status line using finally.',
                                                   ['Catch FileNotFoundError specifically',
                                                    'Use a finally block for the closing message',
                                                    'Do not let the missing file crash the program'],
                                                   'Missing file: missing-report.txt\nAttempt finished',
                                                   'def open_report(path):\n'
                                                   '    try:\n'
                                                   '        with open(path) as handle:\n'
                                                   '            return handle.read()\n'
                                                   '    except FileNotFoundError:\n'
                                                   '        print(f"Missing file: {path}")\n'
                                                   '        return None\n'
                                                   '    finally:\n'
                                                   '        print("Attempt finished")\n'
                                                   '\n'
                                                   'open_report("missing-report.txt")'),
                                                  ('Raise a custom validation exception',
                                                   'Write a custom exception class named NegativeAmountError '
                                                   'and a function that raises it when given a negative '
                                                   'number, then catch it and print a friendly message.',
                                                   ['Define a class that inherits from Exception',
                                                    'Raise the custom exception for negative input',
                                                    'Catch the custom exception and print its message'],
                                                   'Rejected: Amount cannot be negative: -10',
                                                   'class NegativeAmountError(Exception):\n'
                                                   '    pass\n'
                                                   '\n'
                                                   'def record_amount(amount):\n'
                                                   '    if amount < 0:\n'
                                                   '        raise NegativeAmountError(f"Amount cannot be '
                                                   'negative: {amount}")\n'
                                                   '    return amount\n'
                                                   '\n'
                                                   'try:\n'
                                                   '    record_amount(-10)\n'
                                                   'except NegativeAmountError as exc:\n'
                                                   '    print(f"Rejected: {exc}")')],
                                    'mcqs': [('What does Python raise when dividing an integer by zero?',
                                              '',
                                              'ZeroDivisionError',
                                              ['ValueError', 'TypeError', 'IndexError'],
                                              'Division by zero is a distinct runtime condition signaled '
                                              'specifically by ZeroDivisionError.'),
                                             ('Which block always executes regardless of an exception?',
                                              '',
                                              'finally',
                                              ['else', 'except', 'raise'],
                                              'finally is guaranteed to run whether or not the try block '
                                              'raised an exception.'),
                                             ('When does the else clause of a try statement execute?',
                                              '',
                                              'Only when no exception was raised in try',
                                              ['Only when an exception was raised',
                                               'Every time, before finally',
                                               'Only when finally is absent'],
                                              'else runs exclusively on the success path, after try '
                                              'completes without raising.'),
                                             ('Which keyword introduces a new exception?',
                                              '',
                                              'raise',
                                              ['throw', 'except', 'catch'],
                                              'Python uses raise to signal a new or re-raised exception; '
                                              'throw and catch are not Python keywords.'),
                                             ("What exception does int('abc') raise?",
                                              '',
                                              'ValueError',
                                              ['TypeError', 'KeyError', 'AttributeError'],
                                              'A string that cannot be parsed as an integer literal raises '
                                              'ValueError.'),
                                             ('How do you bind a caught exception to a name?',
                                              '',
                                              'except ValueError as exc',
                                              ['except ValueError -> exc',
                                               'except ValueError = exc',
                                               'except ValueError(exc)'],
                                              'The as keyword binds the raised exception instance to the '
                                              'given name inside the except block.'),
                                             ('What is the base class most custom exceptions should inherit '
                                              'from?',
                                              '',
                                              'Exception',
                                              ['BaseException', 'object', 'RuntimeWarning'],
                                              'Exception is the conventional base for user-defined '
                                              'exceptions; BaseException also covers system-exiting signals '
                                              'that should not normally be caught.'),
                                             ('What happens if no except clause matches a raised exception?',
                                              '',
                                              'It propagates up the call stack unhandled',
                                              ['Python silently ignores it',
                                               'It is automatically logged and discarded',
                                               'The program restarts the try block'],
                                              'An unmatched exception keeps propagating until a suitable '
                                              'handler is found or the program terminates.'),
                                             ('Why should except clauses avoid catching a bare Exception '
                                              'unnecessarily?',
                                              '',
                                              'It can hide unrelated bugs that should be visible',
                                              ['It always slows down the program',
                                               'Python forbids catching Exception',
                                               'It deletes the traceback permanently'],
                                              'Catching overly broad exception types can mask real bugs '
                                              'instead of handling one expected failure.'),
                                             ('What does a custom exception class typically add over using a '
                                              'generic exception?',
                                              '',
                                              'A specific, descriptive type that calling code can catch '
                                              'distinctly',
                                              ['Faster program execution',
                                               'Automatic logging to a file',
                                               'Built-in retry logic'],
                                              'A dedicated exception type communicates intent and lets '
                                              'callers catch that specific failure without matching '
                                              'unrelated errors.')]},
            'exception-hierarchy-and-multiple-except': {'title': 'The Built-in Exception Hierarchy and '
                                                                 'Multiple Except Clauses',
                                                        'introduction': "Python's built-in exceptions form a "
                                                                        'class hierarchy, with Exception as '
                                                                        'a common ancestor for most error '
                                                                        'types. This lesson explores that '
                                                                        'hierarchy and shows how multiple '
                                                                        'except clauses let one try block '
                                                                        'handle several different failure '
                                                                        'types distinctly.',
                                                        'definition': 'The exception hierarchy is the '
                                                                      "inheritance tree of Python's built-in "
                                                                      'exception classes, rooted at '
                                                                      'BaseException, where catching a '
                                                                      'parent class (such as Exception) also '
                                                                      'catches all of its subclasses (such '
                                                                      'as ValueError and TypeError).',
                                                        'objectives': ['Describe where ValueError, '
                                                                       'TypeError, and KeyError sit in the '
                                                                       'exception hierarchy.',
                                                                       'Write multiple except clauses to '
                                                                       'handle different exception types '
                                                                       'distinctly.',
                                                                       'Catch two exception types in one '
                                                                       'except clause using a tuple.',
                                                                       'Explain why except clause order '
                                                                       'matters when types overlap.'],
                                                        'syntax': 'except SomeError: handles one type; '
                                                                  'multiple except clauses can follow one '
                                                                  'try, each naming a different type; except '
                                                                  '(TypeA, TypeB): handles either type in '
                                                                  'one clause.',
                                                        'real_world': 'A function that both converts a '
                                                                      'string to a number and looks up a '
                                                                      'dictionary key might need to handle '
                                                                      'ValueError from the conversion and '
                                                                      'KeyError from the lookup differently, '
                                                                      'each with its own message.',
                                                        'common_mistake': 'Placing a broad except Exception '
                                                                          'clause before a more specific '
                                                                          'except ValueError clause means '
                                                                          'the specific clause never runs, '
                                                                          'because Python uses the first '
                                                                          'matching except clause in order.',
                                                        'best_practices': 'Order except clauses from most '
                                                                          'specific to most general, use a '
                                                                          'tuple to group exceptions that '
                                                                          'should be handled identically, '
                                                                          'and avoid catching Exception '
                                                                          'unless you truly intend to handle '
                                                                          'any error generically.',
                                                        'note': 'isinstance(err, Exception) is True for '
                                                                'almost all built-in exceptions used in '
                                                                'normal code, since Exception is their '
                                                                'common ancestor; BaseException additionally '
                                                                'covers system-exiting signals like '
                                                                'SystemExit and KeyboardInterrupt.',
                                                        'summary': 'Built-in exceptions form a hierarchy '
                                                                   'rooted at BaseException. Order except '
                                                                   'clauses from specific to general, and '
                                                                   'group related exception types in a tuple '
                                                                   'when they should be handled the same '
                                                                   'way.',
                                                        'examples': [('Handle two exception types distinctly',
                                                                      'def parse_and_lookup(value, table):\n'
                                                                      '    try:\n'
                                                                      '        key = int(value)\n'
                                                                      '        return table[key]\n'
                                                                      '    except ValueError:\n'
                                                                      '        return "Not a valid number"\n'
                                                                      '    except KeyError:\n'
                                                                      '        return "Number not found in '
                                                                      'table"\n'
                                                                      '\n'
                                                                      'table = {1: "one", 2: "two"}\n'
                                                                      'print(parse_and_lookup("1", table))\n'
                                                                      'print(parse_and_lookup("abc", '
                                                                      'table))\n'
                                                                      'print(parse_and_lookup("5", table))',
                                                                      'one\n'
                                                                      'Not a valid number\n'
                                                                      'Number not found in table',
                                                                      'Each except clause handles a distinct '
                                                                      'failure mode with its own tailored '
                                                                      'message.'),
                                                                     ('Catch two types in one except clause',
                                                                      'def safe_cast(value):\n'
                                                                      '    try:\n'
                                                                      '        return int(value) * 2\n'
                                                                      '    except (ValueError, TypeError):\n'
                                                                      '        return None\n'
                                                                      '\n'
                                                                      'print(safe_cast("10"))\n'
                                                                      'print(safe_cast("ten"))\n'
                                                                      'print(safe_cast(None))',
                                                                      '20\nNone\nNone',
                                                                      'A tuple of exception types lets one '
                                                                      'except clause handle both a bad '
                                                                      'string and a wrong type identically.'),
                                                                     ('Order matters: specific before '
                                                                      'general',
                                                                      'def classify(value):\n'
                                                                      '    try:\n'
                                                                      '        return 10 / value\n'
                                                                      '    except ZeroDivisionError:\n'
                                                                      '        return "Cannot divide by '
                                                                      'zero"\n'
                                                                      '    except Exception:\n'
                                                                      '        return "Some other error '
                                                                      'occurred"\n'
                                                                      '\n'
                                                                      'print(classify(2))\n'
                                                                      'print(classify(0))\n'
                                                                      'print(classify("x"))',
                                                                      '5.0\n'
                                                                      'Cannot divide by zero\n'
                                                                      'Some other error occurred',
                                                                      'Placing the specific '
                                                                      'ZeroDivisionError clause first lets '
                                                                      'it run before the general Exception '
                                                                      'clause would otherwise intercept '
                                                                      'it.')],
                                                        'interviews': [('What is the common base class for '
                                                                        'almost all built-in exceptions used '
                                                                        'in everyday code?',
                                                                        'Exception.',
                                                                        'Exception is the ancestor of '
                                                                        'ValueError, TypeError, KeyError, '
                                                                        'and most other commonly caught '
                                                                        'exception types.'),
                                                                       ('What is BaseException?',
                                                                        'The root of the entire exception '
                                                                        'hierarchy, above Exception.',
                                                                        'BaseException also covers '
                                                                        'SystemExit and KeyboardInterrupt, '
                                                                        'which normal code usually should '
                                                                        'not catch broadly.'),
                                                                       ('If you catch Exception, do you also '
                                                                        'catch ValueError?',
                                                                        'Yes, because ValueError is a '
                                                                        'subclass of Exception.',
                                                                        'Catching a parent class in Python '
                                                                        'also matches any of its subclasses, '
                                                                        'due to how except clause matching '
                                                                        'works.'),
                                                                       ('In what order does Python check '
                                                                        'multiple except clauses?',
                                                                        'In the order they are written, '
                                                                        'using the first one that matches.',
                                                                        'Once an earlier except clause '
                                                                        "matches the raised exception's "
                                                                        'type, later except clauses for that '
                                                                        'same try are not checked.'),
                                                                       ('What happens if a general except '
                                                                        'Exception clause is written before '
                                                                        'a more specific except ValueError '
                                                                        'clause?',
                                                                        'The specific clause becomes '
                                                                        'unreachable, because the general '
                                                                        'clause matches first.',
                                                                        'Python does not treat this as an '
                                                                        'error, but it is dead code, since '
                                                                        'Exception already matches '
                                                                        'ValueError before the later clause '
                                                                        'is tried.'),
                                                                       ('How do you handle two different '
                                                                        'exception types the same way in one '
                                                                        'except clause?',
                                                                        'Name both types in a tuple, such as '
                                                                        'except (ValueError, TypeError):.',
                                                                        'This avoids duplicating identical '
                                                                        'handling code across two separate '
                                                                        'except blocks.'),
                                                                       ('What exception type does accessing '
                                                                        'a missing dictionary key raise?',
                                                                        'KeyError.',
                                                                        'table[missing_key] raises KeyError '
                                                                        'if missing_key is not present in '
                                                                        'the dictionary table.'),
                                                                       ('What exception type does an invalid '
                                                                        'list index of the wrong type raise?',
                                                                        'TypeError.',
                                                                        'Using a non-integer, such as a '
                                                                        'string, as a list index raises '
                                                                        'TypeError, while an out-of-range '
                                                                        'integer index raises IndexError.'),
                                                                       ('Why is ordering except clauses from '
                                                                        'specific to general considered best '
                                                                        'practice?',
                                                                        'It ensures a more specific handler '
                                                                        'actually gets a chance to run '
                                                                        'before a broader one intercepts it.',
                                                                        'If a general except Exception '
                                                                        'clause came first, more specific '
                                                                        'handling logic written afterward '
                                                                        'would never execute.'),
                                                                       ('Can you catch SystemExit using '
                                                                        'except Exception?',
                                                                        'No, because SystemExit inherits '
                                                                        'directly from BaseException, not '
                                                                        'Exception.',
                                                                        'This separation is intentional, so '
                                                                        'a broad except Exception clause '
                                                                        'does not accidentally suppress '
                                                                        'program-exit behavior.'),
                                                                       ('What does isinstance(err, '
                                                                        'Exception) tell you about an '
                                                                        'arbitrary caught error object?',
                                                                        'Whether that error is an instance '
                                                                        'of Exception or one of its '
                                                                        'subclasses.',
                                                                        'Nearly every exception raised by '
                                                                        'ordinary code (like ValueError or '
                                                                        'KeyError) satisfies this check, '
                                                                        'since they all inherit from '
                                                                        'Exception.'),
                                                                       ('Is it valid Python syntax to write '
                                                                        'except ValueError after except '
                                                                        'Exception for the same try block?',
                                                                        'Yes, it is syntactically valid, '
                                                                        'though the later clause becomes '
                                                                        'unreachable.',
                                                                        'Python does not raise a SyntaxError '
                                                                        'for this; it simply never reaches '
                                                                        'the later clause at runtime because '
                                                                        'the earlier one already matched.'),
                                                                       ('Why might two unrelated operations '
                                                                        'share one except (TypeA, TypeB) '
                                                                        'clause instead of two separate '
                                                                        'except clauses?',
                                                                        'When both failures should be '
                                                                        'handled identically, a shared tuple '
                                                                        'clause avoids duplicating the same '
                                                                        'response code.',
                                                                        'If the handling logic differs '
                                                                        'between the two failure types, '
                                                                        'separate except clauses are clearer '
                                                                        'than forcing them into one shared '
                                                                        'tuple.'),
                                                                       ('What is a disadvantage of using a '
                                                                        'single except Exception clause for '
                                                                        'everything?',
                                                                        'It can hide the specific type of '
                                                                        'failure, making debugging and '
                                                                        'distinguishing recoverable errors '
                                                                        'from bugs harder.',
                                                                        'A broad except Exception clause '
                                                                        'often returns a generic message '
                                                                        'that does not help identify exactly '
                                                                        'what went wrong.'),
                                                                       ('How would you discover an exception '
                                                                        "class's position in the hierarchy?",
                                                                        'Check its __bases__ attribute or '
                                                                        "consult the Python documentation's "
                                                                        'exception hierarchy chart.',
                                                                        'For example, ValueError.__bases__ '
                                                                        'shows that ValueError directly '
                                                                        'inherits from Exception.')],
                                                        'exercises': [('Handle three different failure types',
                                                                       'Write a function that converts a '
                                                                       'string to an integer and divides 100 '
                                                                       'by it, returning a distinct message '
                                                                       'for a conversion failure, a '
                                                                       'division-by-zero failure, and a '
                                                                       'successful result.',
                                                                       ['Use separate except clauses for '
                                                                        'ValueError and ZeroDivisionError',
                                                                        'Return a distinct message per '
                                                                        'failure type',
                                                                        'Return the numeric result when '
                                                                        'conversion and division both '
                                                                        'succeed'],
                                                                       '25.0\n'
                                                                       'Invalid number\n'
                                                                       'Cannot divide by zero',
                                                                       'def safe_divide_from_string(value):\n'
                                                                       '    try:\n'
                                                                       '        number = int(value)\n'
                                                                       '        return 100 / number\n'
                                                                       '    except ValueError:\n'
                                                                       '        return "Invalid number"\n'
                                                                       '    except ZeroDivisionError:\n'
                                                                       '        return "Cannot divide by '
                                                                       'zero"\n'
                                                                       '\n'
                                                                       'print(safe_divide_from_string("4"))\n'
                                                                       'print(safe_divide_from_string("x"))\n'
                                                                       'print(safe_divide_from_string("0"))'),
                                                                      ('Group two exceptions in one except '
                                                                       'clause',
                                                                       'Write a function that accesses a '
                                                                       'list by index and reports a single '
                                                                       'shared message for both an invalid '
                                                                       'index and a non-integer index using '
                                                                       'one except clause with a tuple of '
                                                                       'exception types.',
                                                                       ['Use one except clause naming a '
                                                                        'tuple of two exception types',
                                                                        'Return the shared message for '
                                                                        'either failure',
                                                                        'Return the found item on success'],
                                                                       'b\n'
                                                                       'Could not retrieve item\n'
                                                                       'Could not retrieve item',
                                                                       'def get_item(items, index):\n'
                                                                       '    try:\n'
                                                                       '        return items[index]\n'
                                                                       '    except (IndexError, TypeError):\n'
                                                                       '        return "Could not retrieve '
                                                                       'item"\n'
                                                                       '\n'
                                                                       'sample = ["a", "b", "c"]\n'
                                                                       'print(get_item(sample, 1))\n'
                                                                       'print(get_item(sample, 10))\n'
                                                                       'print(get_item(sample, "x"))'),
                                                                      ('Demonstrate except clause order',
                                                                       'Write a function with except '
                                                                       'Exception before except ValueError '
                                                                       'and show, by its output, that the '
                                                                       'specific branch is unreachable in '
                                                                       'that order; then fix the order and '
                                                                       'show the specific branch now runs.',
                                                                       ["Show the broken version's output "
                                                                        'first',
                                                                        'Fix the except clause order',
                                                                        "Show the corrected version's output "
                                                                        'demonstrates the specific branch '
                                                                        'running'],
                                                                       'generic handler\nspecific handler',
                                                                       'def broken_order(value):\n'
                                                                       '    try:\n'
                                                                       '        return int(value)\n'
                                                                       '    except Exception:\n'
                                                                       '        return "generic handler"\n'
                                                                       '    except ValueError:\n'
                                                                       '        return "specific handler"\n'
                                                                       '\n'
                                                                       'def fixed_order(value):\n'
                                                                       '    try:\n'
                                                                       '        return int(value)\n'
                                                                       '    except ValueError:\n'
                                                                       '        return "specific handler"\n'
                                                                       '    except Exception:\n'
                                                                       '        return "generic handler"\n'
                                                                       '\n'
                                                                       'print(broken_order("abc"))\n'
                                                                       'print(fixed_order("abc"))')],
                                                        'mcqs': [('Which class is the common ancestor of '
                                                                  'most built-in exceptions used in everyday '
                                                                  'code?',
                                                                  '',
                                                                  'Exception',
                                                                  ['BaseException', 'RuntimeError', 'object'],
                                                                  'Exception is the base class for '
                                                                  'ValueError, TypeError, KeyError, and most '
                                                                  'commonly handled exceptions.'),
                                                                 ('What happens when except Exception is '
                                                                  'written before except ValueError for the '
                                                                  'same try?',
                                                                  '',
                                                                  'The except ValueError clause becomes '
                                                                  'unreachable',
                                                                  ['Python raises a SyntaxError',
                                                                   'Only except ValueError ever runs',
                                                                   'Both clauses always run together'],
                                                                  'Python uses the first matching except '
                                                                  'clause, so a broader Exception clause '
                                                                  'intercepts the error before a later, more '
                                                                  'specific clause is tried.'),
                                                                 ('How do you catch two exception types with '
                                                                  'one except clause?',
                                                                  '',
                                                                  'except (TypeA, TypeB):',
                                                                  ['except TypeA, TypeB:',
                                                                   'except [TypeA, TypeB]:',
                                                                   'except TypeA or TypeB:'],
                                                                  'A tuple of exception types in one except '
                                                                  'clause lets either type be handled by the '
                                                                  'same block.'),
                                                                 ('What exception does accessing a missing '
                                                                  'dictionary key raise?',
                                                                  '',
                                                                  'KeyError',
                                                                  ['ValueError',
                                                                   'IndexError',
                                                                   'AttributeError'],
                                                                  'KeyError is specifically raised when a '
                                                                  'dictionary lookup key is not present.'),
                                                                 ('Does catching Exception also catch '
                                                                  'ValueError?',
                                                                  '',
                                                                  'Yes, because ValueError is a subclass of '
                                                                  'Exception',
                                                                  ['No, they are unrelated classes',
                                                                   'Only if ValueError is imported first',
                                                                   'Only inside a function, not at module '
                                                                   'level'],
                                                                  'Catching a parent exception class also '
                                                                  'matches any of its subclasses.'),
                                                                 ('Which exception class sits above '
                                                                  'Exception in the hierarchy?',
                                                                  '',
                                                                  'BaseException',
                                                                  ['RuntimeError',
                                                                   'StopIteration',
                                                                   'ArithmeticError'],
                                                                  'BaseException is the root of the entire '
                                                                  'exception hierarchy, with Exception as '
                                                                  'one of its subclasses.'),
                                                                 ('Why should except clauses be ordered from '
                                                                  'specific to general?',
                                                                  '',
                                                                  'So more specific handlers get a chance to '
                                                                  'run before a general one intercepts the '
                                                                  'error',
                                                                  ['Because Python requires alphabetical '
                                                                   'order',
                                                                   'Because general exceptions run faster '
                                                                   'when listed last',
                                                                   'Because specific exceptions cannot be '
                                                                   'named after general ones'],
                                                                  'Python checks except clauses in order, so '
                                                                  'specific-before-general ordering ensures '
                                                                  'the right handler runs.'),
                                                                 ('Why does except Exception not catch '
                                                                  'SystemExit?',
                                                                  '',
                                                                  'SystemExit inherits directly from '
                                                                  'BaseException, not Exception',
                                                                  ['There is no difference; they always '
                                                                   'overlap',
                                                                   'SystemExit is a subclass of ValueError',
                                                                   'SystemExit cannot be caught at all'],
                                                                  "SystemExit's direct inheritance from "
                                                                  'BaseException (bypassing Exception) is '
                                                                  'why except Exception does not catch it.'),
                                                                 ('What is one benefit of handling '
                                                                  'ValueError and KeyError in separate '
                                                                  'except clauses instead of one combined '
                                                                  'clause?',
                                                                  '',
                                                                  'Each failure type can get a distinct, '
                                                                  'more helpful message',
                                                                  ['Python requires separate clauses for '
                                                                   'different types',
                                                                   'It always runs faster',
                                                                   'It prevents the function from returning '
                                                                   'a value'],
                                                                  'Separate except clauses let each failure '
                                                                  'type produce a tailored response instead '
                                                                  'of one generic message for every case.'),
                                                                 ('What does isinstance(err, Exception) '
                                                                  'check?',
                                                                  '',
                                                                  'Whether err is an instance of Exception '
                                                                  'or one of its subclasses',
                                                                  ['Whether err equals the string '
                                                                   "'Exception'",
                                                                   'Whether err was raised more than once',
                                                                   'Whether err has a __str__ method'],
                                                                  'isinstance checks whether an object '
                                                                  'belongs to a given class or any of its '
                                                                  'subclasses in the inheritance '
                                                                  'hierarchy.')]},
            'raising-chaining-and-custom-exceptions': {'title': 'Raising, Chaining, and Custom Exception '
                                                                'Classes in Depth',
                                                       'introduction': 'Beyond catching exceptions, Python '
                                                                       'lets you raise new ones deliberately '
                                                                       'and chain them to an original cause. '
                                                                       'This lesson covers raising with a '
                                                                       'message, re-raising, chaining with '
                                                                       'raise ... from, and building a small '
                                                                       'custom exception hierarchy.',
                                                       'definition': 'Exception chaining links a newly '
                                                                     'raised exception to the exception that '
                                                                     'caused it, preserving both tracebacks; '
                                                                     'raise ... from explicit_cause sets '
                                                                     'that link deliberately, while an '
                                                                     'implicit chain forms automatically '
                                                                     'when a new exception is raised inside '
                                                                     'an except block.',
                                                       'objectives': ['Raise a new exception from inside an '
                                                                      'except block and inspect its '
                                                                      '__cause__.',
                                                                      'Use raise ... from None to suppress '
                                                                      'an unwanted implicit chain.',
                                                                      'Design a small hierarchy of custom '
                                                                      'exception classes with a shared base.',
                                                                      'Re-raise a caught exception unchanged '
                                                                      'using a bare raise statement.'],
                                                       'syntax': "raise NewError('message') from "
                                                                 'original_error sets an explicit cause. A '
                                                                 'bare raise inside an except block '
                                                                 're-raises the exception currently being '
                                                                 "handled. raise NewError('message') from "
                                                                 'None suppresses chaining entirely.',
                                                       'real_world': 'A data-loading function might catch a '
                                                                     'low-level ValueError during parsing '
                                                                     'and raise a higher-level, more '
                                                                     'meaningful ConfigurationError from it, '
                                                                     'so callers see a clear error while the '
                                                                     'original cause remains available for '
                                                                     'debugging.',
                                                       'common_mistake': 'Raising a new exception inside an '
                                                                         'except block without using from '
                                                                         'None or from the original error '
                                                                         'still creates an implicit chain, '
                                                                         'which can be confusing if the new '
                                                                         'exception is unrelated to the '
                                                                         'original cause and chaining was '
                                                                         'not intended.',
                                                       'best_practices': 'Use raise NewError(...) from '
                                                                         'original_error when the new '
                                                                         'exception is caused by the '
                                                                         'original, use from None only when '
                                                                         'the original truly adds no useful '
                                                                         'context, and keep a custom '
                                                                         'exception hierarchy shallow and '
                                                                         'purpose-driven.',
                                                       'note': 'The exception currently being handled inside '
                                                               'an except block is accessible via '
                                                               'sys.exc_info() or simply by referencing the '
                                                               'name bound with except SomeError as exc:.',
                                                       'summary': 'Use raise ... from to chain a new '
                                                                  'exception to its cause deliberately, '
                                                                  'raise ... from None to suppress an '
                                                                  'unwanted chain, and a bare raise to '
                                                                  're-raise the current exception unchanged. '
                                                                  'Group custom exceptions under one shared '
                                                                  'base class.',
                                                       'examples': [('Chain a new exception to its cause',
                                                                     'class ConfigurationError(Exception):\n'
                                                                     '    pass\n'
                                                                     '\n'
                                                                     'def load_setting(value):\n'
                                                                     '    try:\n'
                                                                     '        return int(value)\n'
                                                                     '    except ValueError as exc:\n'
                                                                     '        raise '
                                                                     'ConfigurationError(f"Invalid setting '
                                                                     'value: {value!r}") from exc\n'
                                                                     '\n'
                                                                     'try:\n'
                                                                     '    load_setting("not-a-number")\n'
                                                                     'except ConfigurationError as exc:\n'
                                                                     '    print(exc)\n'
                                                                     '    '
                                                                     'print(type(exc.__cause__).__name__)',
                                                                     "Invalid setting value: 'not-a-number'\n"
                                                                     'ValueError',
                                                                     'raise ... from exc explicitly records '
                                                                     'the original ValueError as this '
                                                                     "ConfigurationError's cause."),
                                                                    ('Suppress chaining with from None',
                                                                     'class ValidationError(Exception):\n'
                                                                     '    pass\n'
                                                                     '\n'
                                                                     'def validate_age(value):\n'
                                                                     '    try:\n'
                                                                     '        age = int(value)\n'
                                                                     '    except ValueError:\n'
                                                                     '        raise ValidationError("Age '
                                                                     'must be a whole number") from None\n'
                                                                     '    if age < 0:\n'
                                                                     '        raise ValidationError("Age '
                                                                     'cannot be negative")\n'
                                                                     '    return age\n'
                                                                     '\n'
                                                                     'try:\n'
                                                                     '    validate_age("abc")\n'
                                                                     'except ValidationError as exc:\n'
                                                                     '    print(exc)\n'
                                                                     '    print(exc.__cause__)',
                                                                     'Age must be a whole number\nNone',
                                                                     'from None explicitly suppresses '
                                                                     'chaining, so __cause__ is None even '
                                                                     'though a ValueError triggered this '
                                                                     'ValidationError.'),
                                                                    ('Re-raise the current exception '
                                                                     'unchanged',
                                                                     'def process(value):\n'
                                                                     '    try:\n'
                                                                     '        return 100 / value\n'
                                                                     '    except ZeroDivisionError:\n'
                                                                     '        print("Logging the failure '
                                                                     'before re-raising")\n'
                                                                     '        raise\n'
                                                                     '\n'
                                                                     'try:\n'
                                                                     '    process(0)\n'
                                                                     'except ZeroDivisionError:\n'
                                                                     '    print("Caught the re-raised '
                                                                     'original exception")',
                                                                     'Logging the failure before re-raising\n'
                                                                     'Caught the re-raised original '
                                                                     'exception',
                                                                     'A bare raise re-raises the exact same '
                                                                     'exception object and traceback after '
                                                                     'logging, letting the caller still '
                                                                     'handle it.')],
                                                       'interviews': [('What does raise NewError(...) from '
                                                                       'original_error do?',
                                                                       'It raises a new exception and '
                                                                       'explicitly records original_error as '
                                                                       'its cause.',
                                                                       "The new exception's __cause__ "
                                                                       'attribute is set to original_error, '
                                                                       'and both tracebacks are shown when '
                                                                       'the error is uncaught.'),
                                                                      ('What does raise ... from None do?',
                                                                       'It raises a new exception while '
                                                                       'suppressing the automatic chaining '
                                                                       'to whatever exception was being '
                                                                       'handled.',
                                                                       'This is useful when the original '
                                                                       'low-level exception adds no useful '
                                                                       'context for the caller.'),
                                                                      ('What happens if you raise a new '
                                                                       'exception inside an except block '
                                                                       'without from?',
                                                                       'Python still creates an implicit '
                                                                       "chain, shown as 'During handling of "
                                                                       'the above exception, another '
                                                                       "exception occurred'.",
                                                                       'This implicit chaining happens '
                                                                       'automatically whenever a new '
                                                                       'exception is raised while another is '
                                                                       'already being handled.'),
                                                                      ('What does a bare raise statement '
                                                                       '(with no arguments) do inside an '
                                                                       'except block?',
                                                                       'It re-raises the exception currently '
                                                                       'being handled, unchanged.',
                                                                       'This is useful for logging or side '
                                                                       'effects before letting the original '
                                                                       'exception continue propagating to '
                                                                       'the caller.'),
                                                                      ('What is __cause__ on an exception '
                                                                       'object?',
                                                                       'A reference to the exception '
                                                                       'explicitly chained to it via raise '
                                                                       '... from.',
                                                                       'exc.__cause__ is None unless raise '
                                                                       '... from was used (or set to None '
                                                                       'explicitly) when the exception was '
                                                                       'raised.'),
                                                                      ('Why build a shared base class for a '
                                                                       'group of custom exceptions?',
                                                                       'So callers can catch the base class '
                                                                       'to handle any exception in that '
                                                                       'family with one except clause.',
                                                                       'For example, except AppError catches '
                                                                       'both NotFoundError and '
                                                                       'PermissionDeniedError if both '
                                                                       'inherit from AppError.'),
                                                                      ('When is raise ... from '
                                                                       'original_error more helpful than '
                                                                       'raise ... from None?',
                                                                       "When the original exception's "
                                                                       'details are genuinely useful context '
                                                                       'for diagnosing the new error.',
                                                                       'Chaining keeps both the original '
                                                                       'low-level error and the new '
                                                                       'higher-level message visible in the '
                                                                       'traceback.'),
                                                                      ('Can a custom exception class accept '
                                                                       'additional data beyond a message?',
                                                                       'Yes, by overriding __init__ to store '
                                                                       'extra attributes.',
                                                                       "A custom exception's __init__ can "
                                                                       'call super().__init__(message) and '
                                                                       'also save fields like an error code '
                                                                       'for programmatic handling.'),
                                                                      ("What does KeyError('port') print as "
                                                                       'its string representation?',
                                                                       "'port', including the quotes, "
                                                                       "because KeyError's string form is "
                                                                       'the repr of its argument.',
                                                                       'This differs from most exceptions, '
                                                                       'whose str() form is usually the '
                                                                       'plain message text without extra '
                                                                       'quoting.'),
                                                                      ('Why re-raise an exception after '
                                                                       'logging it instead of swallowing it?',
                                                                       'So the caller still sees the failure '
                                                                       'and can handle or report it '
                                                                       'appropriately.',
                                                                       'Logging alone, without re-raising, '
                                                                       'could hide a real failure from code '
                                                                       'further up the call stack that needs '
                                                                       'to react to it.'),
                                                                      ('What is the difference between a '
                                                                       'bare raise and raise '
                                                                       'SameType(message) inside an except '
                                                                       'block?',
                                                                       'A bare raise preserves the original '
                                                                       'exception object and traceback '
                                                                       'exactly; constructing a new instance '
                                                                       'creates a distinct exception.',
                                                                       'Re-raising the same object keeps its '
                                                                       'original traceback and any '
                                                                       'attributes intact, while creating a '
                                                                       'new one starts fresh.'),
                                                                      ('How many levels deep should a custom '
                                                                       'exception hierarchy typically go?',
                                                                       'As shallow as the problem domain '
                                                                       'genuinely needs, often just one base '
                                                                       'class and a handful of direct '
                                                                       'subclasses.',
                                                                       'An overly deep hierarchy adds '
                                                                       'complexity without a corresponding '
                                                                       'benefit for most applications.'),
                                                                      ('What traceback information does '
                                                                       'Python show for a chained exception?',
                                                                       "Both the original exception's "
                                                                       "traceback and the new exception's "
                                                                       'traceback, connected by a chaining '
                                                                       'message.',
                                                                       'This helps developers see the full '
                                                                       'causal chain instead of only the '
                                                                       'final, outermost exception.'),
                                                                      ('If a function catches an exception '
                                                                       'only to re-raise it immediately with '
                                                                       'no other action, is that useful?',
                                                                       'Only if it adds value, such as '
                                                                       'logging; otherwise, it is '
                                                                       'unnecessary and the try/except could '
                                                                       'often be removed entirely.',
                                                                       'A try/except that does nothing but '
                                                                       're-raise, with no added behavior, '
                                                                       'usually indicates unnecessary code.'),
                                                                      ('What is a practical example of '
                                                                       'chaining with from?',
                                                                       'Converting a low-level ValueError '
                                                                       'from int() into a higher-level '
                                                                       'ConfigurationError that is more '
                                                                       'meaningful to the caller.',
                                                                       'The caller sees a clear, '
                                                                       'domain-specific error message, while '
                                                                       'the original ValueError remains '
                                                                       'available via __cause__ for '
                                                                       'debugging.')],
                                                       'exercises': [('Build a two-level custom exception '
                                                                      'hierarchy',
                                                                      'Define a base AppError exception and '
                                                                      'two subclasses, NotFoundError and '
                                                                      'PermissionDeniedError, then write a '
                                                                      'function that raises the appropriate '
                                                                      'subclass based on an input code and '
                                                                      "print the caught exception's class "
                                                                      'name.',
                                                                      ['Define a shared base exception class',
                                                                       'Define two subclasses of that base',
                                                                       'Raise the correct subclass based on '
                                                                       'input and print its class name'],
                                                                      'NotFoundError',
                                                                      'class AppError(Exception):\n'
                                                                      '    pass\n'
                                                                      '\n'
                                                                      'class NotFoundError(AppError):\n'
                                                                      '    pass\n'
                                                                      '\n'
                                                                      'class '
                                                                      'PermissionDeniedError(AppError):\n'
                                                                      '    pass\n'
                                                                      '\n'
                                                                      'def check_access(code):\n'
                                                                      '    if code == 404:\n'
                                                                      '        raise NotFoundError("Resource '
                                                                      'not found")\n'
                                                                      '    if code == 403:\n'
                                                                      '        raise '
                                                                      'PermissionDeniedError("Access '
                                                                      'denied")\n'
                                                                      '    return "OK"\n'
                                                                      '\n'
                                                                      'try:\n'
                                                                      '    check_access(404)\n'
                                                                      'except AppError as exc:\n'
                                                                      '    print(type(exc).__name__)'),
                                                                     ('Chain an exception with a clear cause',
                                                                      'Write a function that parses a '
                                                                      'configuration value and raises a '
                                                                      'custom AppConfigError chained to the '
                                                                      'original ValueError, then print both '
                                                                      'the new message and the original '
                                                                      "cause's message.",
                                                                      ['Define a custom exception class',
                                                                       'Use raise ... from to chain to the '
                                                                       'original exception',
                                                                       "Print both the new exception's "
                                                                       "message and its __cause__'s message"],
                                                                      'timeout must be an integer\n'
                                                                      'invalid literal for int() with base '
                                                                      "10: 'soon'",
                                                                      'class AppConfigError(Exception):\n'
                                                                      '    pass\n'
                                                                      '\n'
                                                                      'def parse_timeout(value):\n'
                                                                      '    try:\n'
                                                                      '        return int(value)\n'
                                                                      '    except ValueError as exc:\n'
                                                                      '        raise AppConfigError("timeout '
                                                                      'must be an integer") from exc\n'
                                                                      '\n'
                                                                      'try:\n'
                                                                      '    parse_timeout("soon")\n'
                                                                      'except AppConfigError as exc:\n'
                                                                      '    print(exc)\n'
                                                                      '    print(exc.__cause__)'),
                                                                     ('Re-raise after adding a log message',
                                                                      'Write a function that catches a '
                                                                      'KeyError, prints a log message naming '
                                                                      'the missing key, and then re-raises '
                                                                      'the same exception unchanged for the '
                                                                      'caller to handle.',
                                                                      ['Catch KeyError and bind it to a name',
                                                                       'Print a log message that includes '
                                                                       'the missing key',
                                                                       'Re-raise the exact same exception '
                                                                       'using a bare raise'],
                                                                      "Missing configuration key: 'port'\n"
                                                                      'Caller handled the missing key',
                                                                      'def get_config_value(config, key):\n'
                                                                      '    try:\n'
                                                                      '        return config[key]\n'
                                                                      '    except KeyError as exc:\n'
                                                                      '        print(f"Missing configuration '
                                                                      'key: {exc}")\n'
                                                                      '        raise\n'
                                                                      '\n'
                                                                      'config = {"host": "localhost"}\n'
                                                                      'try:\n'
                                                                      '    get_config_value(config, "port")\n'
                                                                      'except KeyError:\n'
                                                                      '    print("Caller handled the missing '
                                                                      'key")')],
                                                       'mcqs': [('What does raise NewError(...) from '
                                                                 'original_error set on the new exception?',
                                                                 '',
                                                                 'Its __cause__ attribute, pointing to '
                                                                 'original_error',
                                                                 ['Its __name__ attribute',
                                                                  'A new traceback for original_error',
                                                                  "The new exception's message text only"],
                                                                 'The from clause explicitly links the new '
                                                                 "exception's __cause__ to the given "
                                                                 'original exception.'),
                                                                ('What does raise ... from None accomplish?',
                                                                 '',
                                                                 'Suppresses the automatic chaining to the '
                                                                 'exception currently being handled',
                                                                 ['Deletes the new exception immediately',
                                                                  'Prevents the new exception from ever '
                                                                  'being caught',
                                                                  'Converts the new exception into a '
                                                                  'warning'],
                                                                 'from None explicitly tells Python not to '
                                                                 'chain to whatever exception was being '
                                                                 'handled when the new one was raised.'),
                                                                ('What does a bare raise (no arguments) do '
                                                                 'inside an except block?',
                                                                 '',
                                                                 'Re-raises the exception currently being '
                                                                 'handled, unchanged',
                                                                 ['Raises a new, generic Exception',
                                                                  'Suppresses the exception silently',
                                                                  'Raises a SyntaxError'],
                                                                 'A bare raise re-raises the original '
                                                                 'exception object with its original '
                                                                 'traceback intact.'),
                                                                ('Why might you define a shared base class '
                                                                 'for several custom exceptions?',
                                                                 '',
                                                                 'So callers can catch all of them at once '
                                                                 'using the base class',
                                                                 ['Because Python requires all exceptions to '
                                                                  'share one base class',
                                                                  'To make the exceptions run faster',
                                                                  'To avoid writing an __init__ method'],
                                                                 'A shared base class lets code write one '
                                                                 'except clause that handles the whole '
                                                                 'family of related exceptions.'),
                                                                ('What is __cause__ on an exception?',
                                                                 '',
                                                                 'A reference to the exception explicitly '
                                                                 'chained to it via raise ... from',
                                                                 ["The exception's error message as a string",
                                                                  'The line number where it was raised',
                                                                  'A list of all except clauses that could '
                                                                  'catch it'],
                                                                 '__cause__ holds the exception object '
                                                                 'passed after the from keyword, or None if '
                                                                 'no explicit cause was set.'),
                                                                ('What happens if you raise a new exception '
                                                                 'inside an except block without using from?',
                                                                 '',
                                                                 'Python still creates an implicit chain to '
                                                                 'the exception being handled',
                                                                 ['Python raises a SyntaxError',
                                                                  'The original exception is discarded with '
                                                                  'no trace',
                                                                  'Nothing is chained under any '
                                                                  'circumstances'],
                                                                 'Implicit chaining happens automatically '
                                                                 'for any exception raised while another is '
                                                                 'already being handled.'),
                                                                ('What is a common reason to re-raise an '
                                                                 'exception after catching it?',
                                                                 '',
                                                                 'To log or react to it while still letting '
                                                                 'the caller see the failure',
                                                                 ['Because Python requires every except '
                                                                  'block to re-raise',
                                                                  'To convert it into a warning '
                                                                  'automatically',
                                                                  'To stop the program from printing a '
                                                                  'traceback'],
                                                                 "Re-raising preserves the failure's "
                                                                 'visibility to callers while still allowing '
                                                                 'local logging or cleanup first.'),
                                                                ("What does KeyError('port') print when "
                                                                 'converted to a string?',
                                                                 '',
                                                                 "'port', including the surrounding quotes",
                                                                 ['port, without quotes',
                                                                  'KeyError: port',
                                                                  'An empty string'],
                                                                 "KeyError's string form is the repr of its "
                                                                 'first argument, which includes quote marks '
                                                                 'for a string key.'),
                                                                ('When is raise ... from None most '
                                                                 'appropriate?',
                                                                 '',
                                                                 'When the original exception adds no useful '
                                                                 'context for the caller',
                                                                 ['Whenever performance matters',
                                                                  'Only inside loops',
                                                                  'Only for built-in exceptions, never '
                                                                  'custom ones'],
                                                                 'from None is used to deliberately omit a '
                                                                 'chain that would otherwise be noisy or '
                                                                 'unhelpful.'),
                                                                ('What is one reason to keep a custom '
                                                                 'exception hierarchy shallow?',
                                                                 '',
                                                                 'Excessive depth adds complexity without a '
                                                                 'clear corresponding benefit',
                                                                 ['Python limits exception hierarchies to '
                                                                  'two levels',
                                                                  'Deep hierarchies cause a RecursionError '
                                                                  'automatically',
                                                                  'Shallow hierarchies run in a separate '
                                                                  'thread'],
                                                                 'A hierarchy should be as deep as the '
                                                                 'problem genuinely requires, and no deeper, '
                                                                 'to stay maintainable.')]},
            'cleanup-with-try-finally-and-context-managers': {'title': 'Cleaning Up Resources with '
                                                                       'try/finally and Context Managers',
                                                              'introduction': 'Reliable programs must '
                                                                              'release resources like files, '
                                                                              'locks, or connections even '
                                                                              'when an error occurs partway '
                                                                              'through. This lesson '
                                                                              'contrasts manual cleanup with '
                                                                              'try/finally against the '
                                                                              'clearer, less error-prone '
                                                                              'with-statement context '
                                                                              'manager approach.',
                                                              'definition': 'A context manager is an object '
                                                                            'implementing __enter__ and '
                                                                            '__exit__ that the with '
                                                                            'statement uses to guarantee '
                                                                            'setup and cleanup code runs, '
                                                                            'even if an exception occurs '
                                                                            'inside the block.',
                                                              'objectives': ['Use try/finally to guarantee '
                                                                             'cleanup code runs even after '
                                                                             'an exception.',
                                                                             'Write a class-based context '
                                                                             'manager implementing __enter__ '
                                                                             'and __exit__.',
                                                                             'Use the '
                                                                             'contextlib.contextmanager '
                                                                             'decorator to write a context '
                                                                             'manager as a generator '
                                                                             'function.',
                                                                             'Explain how a context '
                                                                             "manager's __exit__ can "
                                                                             'suppress an exception.'],
                                                              'syntax': 'try: ... finally: cleanup() always '
                                                                        'runs cleanup. A class context '
                                                                        'manager defines __enter__(self) and '
                                                                        '__exit__(self, exc_type, exc_value, '
                                                                        'traceback). @contextmanager turns a '
                                                                        'generator function with one yield '
                                                                        'into a context manager usable with '
                                                                        'with.',
                                                              'real_world': 'Database connections, file '
                                                                            'handles, and network sockets '
                                                                            'are commonly wrapped in context '
                                                                            'managers so a with block '
                                                                            'guarantees they are closed or '
                                                                            'released, even if the code '
                                                                            'inside raises an exception.',
                                                              'common_mistake': 'Forgetting that __exit__ '
                                                                                'returning a truthy value '
                                                                                'suppresses the exception '
                                                                                'entirely, which can '
                                                                                'silently hide real errors '
                                                                                'if done unintentionally.',
                                                              'best_practices': 'Prefer a context manager '
                                                                                '(class-based or via '
                                                                                '@contextmanager) over '
                                                                                'manual try/finally when a '
                                                                                'resource needs guaranteed '
                                                                                'cleanup, and only suppress '
                                                                                'exceptions in __exit__ when '
                                                                                'that is truly the intended '
                                                                                'behavior.',
                                                              'note': 'The with statement calls __enter__ '
                                                                      'before the block runs and always '
                                                                      'calls __exit__ when the block exits, '
                                                                      'whether normally or via an exception.',
                                                              'summary': 'try/finally guarantees cleanup '
                                                                         'code runs. A context manager '
                                                                         'formalizes this pattern with '
                                                                         '__enter__/__exit__ (or '
                                                                         '@contextmanager), making '
                                                                         'guaranteed setup and cleanup '
                                                                         'reusable and explicit via the with '
                                                                         'statement.',
                                                              'examples': [('Guarantee cleanup with '
                                                                            'try/finally',
                                                                            'def process_value(value):\n'
                                                                            '    print("Acquiring '
                                                                            'resource")\n'
                                                                            '    try:\n'
                                                                            '        return 100 / value\n'
                                                                            '    finally:\n'
                                                                            '        print("Releasing '
                                                                            'resource")\n'
                                                                            '\n'
                                                                            'try:\n'
                                                                            '    process_value(0)\n'
                                                                            'except ZeroDivisionError:\n'
                                                                            '    print("Caught the division '
                                                                            'error")',
                                                                            'Acquiring resource\n'
                                                                            'Releasing resource\n'
                                                                            'Caught the division error',
                                                                            'finally still runs even though '
                                                                            'the try block raised '
                                                                            'ZeroDivisionError, guaranteeing '
                                                                            'the release message prints.'),
                                                                           ('A class-based context manager',
                                                                            'class Resource:\n'
                                                                            '    def __enter__(self):\n'
                                                                            '        print("Opening '
                                                                            'resource")\n'
                                                                            '        return self\n'
                                                                            '\n'
                                                                            '    def __exit__(self, '
                                                                            'exc_type, exc_value, '
                                                                            'traceback):\n'
                                                                            '        print("Closing '
                                                                            'resource")\n'
                                                                            '        return False\n'
                                                                            '\n'
                                                                            '    def use(self):\n'
                                                                            '        return "used resource"\n'
                                                                            '\n'
                                                                            'with Resource() as resource:\n'
                                                                            '    print(resource.use())',
                                                                            'Opening resource\n'
                                                                            'used resource\n'
                                                                            'Closing resource',
                                                                            '__enter__ runs when the with '
                                                                            'block starts and __exit__ runs '
                                                                            'when it ends, bracketing the '
                                                                            "block's code."),
                                                                           ('A generator-based context '
                                                                            'manager with contextlib',
                                                                            'from contextlib import '
                                                                            'contextmanager\n'
                                                                            '\n'
                                                                            '@contextmanager\n'
                                                                            'def timer_block(label):\n'
                                                                            '    print(f"Starting {label}")\n'
                                                                            '    yield\n'
                                                                            '    print(f"Finished {label}")\n'
                                                                            '\n'
                                                                            'with timer_block("task"):\n'
                                                                            '    print("Doing work")',
                                                                            'Starting task\n'
                                                                            'Doing work\n'
                                                                            'Finished task',
                                                                            'Code before yield acts as '
                                                                            '__enter__ and code after yield '
                                                                            'acts as __exit__ for this '
                                                                            'generator-based context '
                                                                            'manager.')],
                                                              'interviews': [('What does try/finally '
                                                                              'guarantee?',
                                                                              "That the finally block's code "
                                                                              'runs whether or not the try '
                                                                              'block raised an exception.',
                                                                              'finally always executes, '
                                                                              'including when the try block '
                                                                              'returns normally, raises, or '
                                                                              'even if an earlier except '
                                                                              'block itself raises.'),
                                                                             ('What two special methods does '
                                                                              'a class-based context manager '
                                                                              'implement?',
                                                                              '__enter__ and __exit__.',
                                                                              '__enter__ runs when the with '
                                                                              'block starts, and __exit__ '
                                                                              'runs when it ends, whether '
                                                                              'normally or due to an '
                                                                              'exception.'),
                                                                             ('What does __exit__ receive as '
                                                                              'arguments when an exception '
                                                                              'occurred?',
                                                                              'The exception type, value, '
                                                                              'and traceback.',
                                                                              'If no exception occurred, '
                                                                              'these three arguments are all '
                                                                              'None.'),
                                                                             ('What happens if __exit__ '
                                                                              'returns a truthy value?',
                                                                              'The exception, if any, is '
                                                                              'suppressed and does not '
                                                                              'propagate further.',
                                                                              'Returning False (or None) '
                                                                              'from __exit__ lets any '
                                                                              'exception continue '
                                                                              'propagating normally after '
                                                                              'cleanup.'),
                                                                             ('What does the @contextmanager '
                                                                              'decorator from contextlib do?',
                                                                              'It turns a generator function '
                                                                              'with exactly one yield into a '
                                                                              'usable context manager.',
                                                                              'Code before the yield runs as '
                                                                              '__enter__, and code after the '
                                                                              'yield runs as __exit__, '
                                                                              'including handling for '
                                                                              'exceptions raised inside the '
                                                                              'with block.'),
                                                                             ('Why prefer a context manager '
                                                                              'over manual try/finally for '
                                                                              'resource cleanup?',
                                                                              'A context manager packages '
                                                                              'setup and cleanup together '
                                                                              'and is reusable via a simple '
                                                                              'with statement.',
                                                                              'Manual try/finally must be '
                                                                              'repeated at every call site, '
                                                                              'while a context manager '
                                                                              'centralizes that logic once.'),
                                                                             ('What is returned from '
                                                                              '__enter__ and how is it used?',
                                                                              'Whatever __enter__ returns '
                                                                              'becomes the value bound by as '
                                                                              'in the with statement.',
                                                                              'with Resource() as resource: '
                                                                              'binds resource to whatever '
                                                                              'Resource.__enter__ returned, '
                                                                              'often self.'),
                                                                             ('What happens to a with '
                                                                              "block's cleanup if the code "
                                                                              'inside raises an exception?',
                                                                              "The context manager's "
                                                                              '__exit__ is still called '
                                                                              'before the exception '
                                                                              'propagates further.',
                                                                              'This guarantees resources are '
                                                                              'released even when the with '
                                                                              "block's body fails partway "
                                                                              'through.'),
                                                                             ('Can a context manager '
                                                                              'suppress an exception '
                                                                              'deliberately?',
                                                                              'Yes, by having __exit__ '
                                                                              'return a truthy value when it '
                                                                              'decides to suppress it.',
                                                                              'This is a less common '
                                                                              'pattern, typically reserved '
                                                                              'for cases where recovering '
                                                                              'silently from a specific '
                                                                              'exception is genuinely '
                                                                              'intended.'),
                                                                             ('What is the risk of a context '
                                                                              'manager that always returns '
                                                                              'True from __exit__?',
                                                                              'It silently suppresses every '
                                                                              'exception raised inside the '
                                                                              'with block, which can hide '
                                                                              'real bugs.',
                                                                              'Unless suppressing every '
                                                                              'exception is truly intended, '
                                                                              '__exit__ should return False '
                                                                              '(or None) so errors remain '
                                                                              'visible.'),
                                                                             ('What is the equivalent of '
                                                                              "__enter__'s setup code in a "
                                                                              '@contextmanager generator '
                                                                              'function?',
                                                                              'The code written before the '
                                                                              'yield statement.',
                                                                              'Everything before yield runs '
                                                                              'when the with block starts, '
                                                                              'equivalent to __enter__.'),
                                                                             ('What is the equivalent of '
                                                                              "__exit__'s cleanup code in a "
                                                                              '@contextmanager generator '
                                                                              'function?',
                                                                              'The code written after the '
                                                                              'yield statement.',
                                                                              'Everything after yield runs '
                                                                              'when the with block ends, '
                                                                              'equivalent to __exit__, and '
                                                                              'runs even if the block raised '
                                                                              'an exception.'),
                                                                             ('Why must a @contextmanager '
                                                                              'generator function contain '
                                                                              'exactly one yield in the '
                                                                              'normal path?',
                                                                              'The single yield marks the '
                                                                              'boundary between the setup '
                                                                              '(enter) and cleanup (exit) '
                                                                              'phases of the context '
                                                                              'manager.',
                                                                              'contextlib expects exactly '
                                                                              "one yield to separate 'enter' "
                                                                              "logic from 'exit' logic for a "
                                                                              'single with usage.'),
                                                                             ('Does finally run if the try '
                                                                              'block contains a return '
                                                                              'statement?',
                                                                              'Yes, finally still runs even '
                                                                              'when try returns a value, '
                                                                              'just before the function '
                                                                              'actually returns.',
                                                                              'This is why finally is '
                                                                              'reliable for cleanup even in '
                                                                              'functions that return early '
                                                                              'from inside a try block.'),
                                                                             ('What is a real-world example '
                                                                              'where context managers '
                                                                              'prevent a resource leak?',
                                                                              'Opening a file or database '
                                                                              'connection in a with block '
                                                                              'ensures it is closed even if '
                                                                              'an error occurs while using '
                                                                              'it.',
                                                                              'Without a context manager (or '
                                                                              'equivalent try/finally), an '
                                                                              'exception partway through '
                                                                              'could leave the file handle '
                                                                              'or connection open.')],
                                                              'exercises': [('Guarantee a closing message '
                                                                             'with try/finally',
                                                                             'Write a function that looks up '
                                                                             'a dictionary key inside '
                                                                             'try/finally, always prints a '
                                                                             'closing message, and lets a '
                                                                             "missing key's exception "
                                                                             'continue propagating to the '
                                                                             'caller.',
                                                                             ['Use try/finally around the '
                                                                              'dictionary access without '
                                                                              'catching the exception',
                                                                              "Let a missing key's KeyError "
                                                                              'still propagate after the '
                                                                              'finally block runs',
                                                                              'Print the closing message '
                                                                              'exactly once per call'],
                                                                             'Lookup attempt finished\n'
                                                                             'localhost\n'
                                                                             'Lookup attempt finished\n'
                                                                             'Key was missing',
                                                                             'def get_or_default(data, key, '
                                                                             'default):\n'
                                                                             '    try:\n'
                                                                             '        return data[key]\n'
                                                                             '    finally:\n'
                                                                             '        print("Lookup attempt '
                                                                             'finished")\n'
                                                                             '\n'
                                                                             'config = {"host": '
                                                                             '"localhost"}\n'
                                                                             'print(get_or_default(config, '
                                                                             '"host", "unknown"))\n'
                                                                             'try:\n'
                                                                             '    get_or_default(config, '
                                                                             '"port", "unknown")\n'
                                                                             'except KeyError:\n'
                                                                             '    print("Key was missing")'),
                                                                            ('Write a class-based context '
                                                                             'manager that logs enter and '
                                                                             'exit',
                                                                             'Write a context manager class '
                                                                             'that prints a start message on '
                                                                             'entry and an end message on '
                                                                             'exit, and use it in a with '
                                                                             'block around a simple print '
                                                                             'statement.',
                                                                             ['Implement __enter__ and '
                                                                              '__exit__ on a class',
                                                                              'Return False from __exit__ so '
                                                                              'exceptions still propagate '
                                                                              'normally',
                                                                              'Use the class in a with '
                                                                              'statement'],
                                                                             'Block started\n'
                                                                             'Inside the block\n'
                                                                             'Block ended',
                                                                             'class LoggedBlock:\n'
                                                                             '    def __enter__(self):\n'
                                                                             '        print("Block '
                                                                             'started")\n'
                                                                             '        return self\n'
                                                                             '\n'
                                                                             '    def __exit__(self, '
                                                                             'exc_type, exc_value, '
                                                                             'traceback):\n'
                                                                             '        print("Block ended")\n'
                                                                             '        return False\n'
                                                                             '\n'
                                                                             'with LoggedBlock():\n'
                                                                             '    print("Inside the block")'),
                                                                            ('Write a contextlib-based '
                                                                             'context manager',
                                                                             'Use contextlib.contextmanager '
                                                                             'to write a context manager '
                                                                             'function that prints a message '
                                                                             'before and after the block it '
                                                                             'wraps, then use it around a '
                                                                             'single print statement.',
                                                                             ['Use the @contextmanager '
                                                                              'decorator on a generator '
                                                                              'function',
                                                                              'Include exactly one yield '
                                                                              'statement',
                                                                              'Use the resulting context '
                                                                              'manager in a with statement'],
                                                                             'step: starting\n'
                                                                             'running step\n'
                                                                             'step: done',
                                                                             'from contextlib import '
                                                                             'contextmanager\n'
                                                                             '\n'
                                                                             '@contextmanager\n'
                                                                             'def announce(label):\n'
                                                                             '    print(f"{label}: '
                                                                             'starting")\n'
                                                                             '    yield\n'
                                                                             '    print(f"{label}: done")\n'
                                                                             '\n'
                                                                             'with announce("step"):\n'
                                                                             '    print("running step")')],
                                                              'mcqs': [('What does a try/finally block '
                                                                        'guarantee?',
                                                                        '',
                                                                        'The finally block runs whether or '
                                                                        'not an exception occurred in try',
                                                                        ['The finally block only runs if no '
                                                                         'exception occurred',
                                                                         'The finally block only runs if an '
                                                                         'exception occurred',
                                                                         'The finally block never runs if '
                                                                         'try returns a value'],
                                                                        'finally always executes, regardless '
                                                                        'of whether the try block succeeded, '
                                                                        'failed, or returned early.'),
                                                                       ('Which two special methods does a '
                                                                        'class-based context manager need?',
                                                                        '',
                                                                        '__enter__ and __exit__',
                                                                        ['__init__ and __del__',
                                                                         '__start__ and __stop__',
                                                                         '__open__ and __close__'],
                                                                        'The with statement calls __enter__ '
                                                                        'at the start of the block and '
                                                                        '__exit__ at the end.'),
                                                                       ('What does returning True from '
                                                                        '__exit__ do?',
                                                                        '',
                                                                        'Suppresses any exception raised '
                                                                        'inside the with block',
                                                                        ['Raises a new exception',
                                                                         'Has no special effect',
                                                                         'Closes the Python interpreter'],
                                                                        'A truthy return value from __exit__ '
                                                                        'tells Python the exception has been '
                                                                        'handled and should not propagate '
                                                                        'further.'),
                                                                       ('What does the @contextmanager '
                                                                        'decorator require of its generator '
                                                                        'function?',
                                                                        '',
                                                                        'Exactly one yield statement '
                                                                        'separating setup from cleanup',
                                                                        ['At least two yield statements',
                                                                         'No yield statements at all',
                                                                         'A return statement instead of '
                                                                         'yield'],
                                                                        'The single yield marks the boundary '
                                                                        'between the enter (before yield) '
                                                                        'and exit (after yield) phases.'),
                                                                       ('What value does with Resource() as '
                                                                        'resource bind to resource?',
                                                                        '',
                                                                        'Whatever Resource.__enter__ returns',
                                                                        ['Always None',
                                                                         'The Resource class itself',
                                                                         "The string 'Resource'"],
                                                                        'The value returned by __enter__ '
                                                                        'becomes the object bound after the '
                                                                        'as keyword.'),
                                                                       ('Does __exit__ still get called if '
                                                                        "the with block's code raises an "
                                                                        'exception?',
                                                                        '',
                                                                        'Yes, __exit__ is always called '
                                                                        'before the exception propagates '
                                                                        'further',
                                                                        ['No, __exit__ is skipped entirely '
                                                                         'on an exception',
                                                                         'Only if the exception is a '
                                                                         'KeyError',
                                                                         'Only in Python 2'],
                                                                        'Context managers guarantee __exit__ '
                                                                        'runs for cleanup even when the '
                                                                        'block raises.'),
                                                                       ('What runs before the yield in a '
                                                                        '@contextmanager generator function?',
                                                                        '',
                                                                        'The setup code, equivalent to '
                                                                        '__enter__',
                                                                        ['The cleanup code, equivalent to '
                                                                         '__exit__',
                                                                         'Nothing; code before yield is '
                                                                         'ignored',
                                                                         'Only import statements are allowed '
                                                                         'there'],
                                                                        'Code before yield executes when the '
                                                                        'with block starts, mirroring '
                                                                        "__enter__'s role."),
                                                                       ('Why is a context manager often '
                                                                        'preferred over manual try/finally '
                                                                        'for resource handling?',
                                                                        '',
                                                                        'It packages setup and cleanup '
                                                                        'together, reusable via a single '
                                                                        'with statement',
                                                                        ['It disables exception propagation '
                                                                         'by default',
                                                                         'It is the only way to open a file '
                                                                         'in Python',
                                                                         'It removes the need for any error '
                                                                         'handling at all'],
                                                                        'A context manager centralizes '
                                                                        'guaranteed setup/cleanup logic '
                                                                        'instead of repeating try/finally '
                                                                        'everywhere a resource is used.'),
                                                                       ('What arguments does __exit__ '
                                                                        'receive when no exception occurred?',
                                                                        '',
                                                                        'exc_type, exc_value, and traceback '
                                                                        'are all None',
                                                                        ['It receives no arguments at all',
                                                                         'It receives the return value of '
                                                                         'the with block',
                                                                         'It receives the name of the '
                                                                         'resource only'],
                                                                        'When the with block completes '
                                                                        'without raising, __exit__ still '
                                                                        'receives three arguments, all set '
                                                                        'to None.'),
                                                                       ('What is a risk of a context manager '
                                                                        'whose __exit__ always returns True?',
                                                                        '',
                                                                        'It silently suppresses every '
                                                                        'exception raised inside its with '
                                                                        'block',
                                                                        ['It raises an exception on every '
                                                                         'use',
                                                                         'It prevents __enter__ from ever '
                                                                         'running',
                                                                         'It converts all exceptions into '
                                                                         'KeyboardInterrupt'],
                                                                        'Unconditionally suppressing '
                                                                        'exceptions can hide real bugs that '
                                                                        'should have propagated and been '
                                                                        'noticed.')]},
            'validating-input-data-with-exceptions': {'title': 'Validating Input Data with Exceptions',
                                                      'introduction': 'Validating input early and raising a '
                                                                      'clear exception when it is invalid '
                                                                      'keeps the rest of a program working '
                                                                      'with trustworthy data. This lesson '
                                                                      'builds small validation functions '
                                                                      'that raise descriptive exceptions for '
                                                                      'bad input and shows how to aggregate '
                                                                      'multiple validation failures.',
                                                      'definition': 'Input validation is the practice of '
                                                                    'checking that data meets expected '
                                                                    'constraints (type, range, format) '
                                                                    'before using it, raising a clear '
                                                                    'exception immediately when a constraint '
                                                                    'is violated rather than letting invalid '
                                                                    'data cause confusing failures later.',
                                                      'objectives': ['Write a validation function that '
                                                                     'raises ValueError with a clear message '
                                                                     'for invalid input.',
                                                                     'Validate multiple conditions and raise '
                                                                     'on the first violation.',
                                                                     'Collect multiple validation errors '
                                                                     'into one combined exception message.',
                                                                     'Explain why validating early produces '
                                                                     'clearer errors than failing deep '
                                                                     'inside unrelated code.'],
                                                      'syntax': "if not condition: raise ValueError('clear "
                                                                "message') is the basic validation pattern; "
                                                                'multiple conditions can be checked in '
                                                                'sequence, each with its own raise, or '
                                                                'messages can be collected into a list and '
                                                                'joined into one exception.',
                                                      'real_world': "A registration form's backend typically "
                                                                    'validates age, email format, and '
                                                                    'password length before creating an '
                                                                    'account, raising a clear validation '
                                                                    'error immediately rather than letting '
                                                                    'bad data reach the database layer.',
                                                      'common_mistake': 'Validating too late, deep inside '
                                                                        'unrelated code, produces a '
                                                                        'confusing error far from the actual '
                                                                        'bad input, making it harder to '
                                                                        'trace back to the real mistake.',
                                                      'best_practices': 'Validate input as early as '
                                                                        'possible, raise a specific '
                                                                        'exception type with a clear message '
                                                                        'naming exactly what is wrong, and '
                                                                        'prefer collecting all validation '
                                                                        'errors together over stopping at '
                                                                        'the very first one when a caller '
                                                                        'benefits from seeing every problem '
                                                                        'at once.',
                                                      'note': 'Raising ValueError for invalid values and '
                                                              'TypeError for invalid types follows Python '
                                                              'convention and makes it easier for callers to '
                                                              'catch the kind of problem they expect.',
                                                      'summary': 'Validate input early, raising a clear '
                                                                 'ValueError or TypeError describing exactly '
                                                                 'what is wrong. Collecting multiple '
                                                                 'validation failures into one combined '
                                                                 'message can be more helpful than stopping '
                                                                 'at the first problem.',
                                                      'examples': [('Validate a single field and raise a '
                                                                    'clear error',
                                                                    'def validate_age(age):\n'
                                                                    '    if not isinstance(age, int):\n'
                                                                    '        raise TypeError("age must be an '
                                                                    'integer")\n'
                                                                    '    if age < 0 or age > 120:\n'
                                                                    '        raise ValueError(f"age must be '
                                                                    'between 0 and 120, got {age}")\n'
                                                                    '    return age\n'
                                                                    '\n'
                                                                    'print(validate_age(30))\n'
                                                                    'try:\n'
                                                                    '    validate_age(200)\n'
                                                                    'except ValueError as exc:\n'
                                                                    '    print(exc)',
                                                                    '30\n'
                                                                    'age must be between 0 and 120, got 200',
                                                                    'validate_age raises a descriptive '
                                                                    'ValueError naming the exact invalid '
                                                                    'value, rather than failing silently or '
                                                                    'confusingly.'),
                                                                   ('Validate multiple fields and stop at '
                                                                    'the first failure',
                                                                    'def validate_user(name, age):\n'
                                                                    '    if not name.strip():\n'
                                                                    '        raise ValueError("name cannot '
                                                                    'be blank")\n'
                                                                    '    if age < 18:\n'
                                                                    '        raise ValueError("age must be '
                                                                    'at least 18")\n'
                                                                    '    return f"{name} ({age})"\n'
                                                                    '\n'
                                                                    'print(validate_user("Asha", 25))\n'
                                                                    'try:\n'
                                                                    '    validate_user("", 25)\n'
                                                                    'except ValueError as exc:\n'
                                                                    '    print(exc)',
                                                                    'Asha (25)\nname cannot be blank',
                                                                    'The first failing condition raises '
                                                                    'immediately, stopping further checks '
                                                                    'once one problem is found.'),
                                                                   ('Collect every validation failure into '
                                                                    'one message',
                                                                    'def validate_profile(name, age, '
                                                                    'email):\n'
                                                                    '    errors = []\n'
                                                                    '    if not name.strip():\n'
                                                                    '        errors.append("name cannot be '
                                                                    'blank")\n'
                                                                    '    if age < 18:\n'
                                                                    '        errors.append("age must be at '
                                                                    'least 18")\n'
                                                                    '    if "@" not in email:\n'
                                                                    '        errors.append("email must '
                                                                    'contain \'@\'")\n'
                                                                    '    if errors:\n'
                                                                    '        raise ValueError("; '
                                                                    '".join(errors))\n'
                                                                    '    return "valid profile"\n'
                                                                    '\n'
                                                                    'try:\n'
                                                                    '    validate_profile("", 15, '
                                                                    '"not-an-email")\n'
                                                                    'except ValueError as exc:\n'
                                                                    '    print(exc)',
                                                                    'name cannot be blank; age must be at '
                                                                    "least 18; email must contain '@'",
                                                                    'Collecting every problem into one list, '
                                                                    'then joining it into a single message, '
                                                                    'reports all failures at once instead of '
                                                                    'one at a time.')],
                                                      'interviews': [('What is input validation?',
                                                                      'Checking that data meets expected '
                                                                      'constraints before using it, raising '
                                                                      'a clear exception if it does not.',
                                                                      'Validating early catches bad data '
                                                                      'before it reaches unrelated code that '
                                                                      'would otherwise fail confusingly.'),
                                                                     ('Which built-in exception is '
                                                                      'conventionally raised for an invalid '
                                                                      'value?',
                                                                      'ValueError.',
                                                                      'ValueError signals that a value has '
                                                                      'the right type but an unacceptable '
                                                                      'value, such as a negative age.'),
                                                                     ('Which built-in exception is '
                                                                      'conventionally raised for an invalid '
                                                                      'type?',
                                                                      'TypeError.',
                                                                      'TypeError signals that a value is of '
                                                                      'the wrong type entirely, such as a '
                                                                      'string passed where an integer was '
                                                                      'expected.'),
                                                                     ('Why validate input as early as '
                                                                      'possible?',
                                                                      'So errors are reported close to their '
                                                                      'true cause, rather than causing a '
                                                                      'confusing failure deep inside '
                                                                      'unrelated code.',
                                                                      'A validation error raised right at '
                                                                      'the input boundary is much easier to '
                                                                      'trace back to its real cause than a '
                                                                      'failure several function calls '
                                                                      'later.'),
                                                                     ('What is a benefit of collecting '
                                                                      'multiple validation errors instead of '
                                                                      'stopping at the first one?',
                                                                      'The caller can see every problem with '
                                                                      'the input at once instead of fixing '
                                                                      'them one at a time.',
                                                                      'This is especially useful for a form '
                                                                      'with several fields, where listing '
                                                                      'all invalid fields saves the user '
                                                                      'repeated submit attempts.'),
                                                                     ('What should a good validation error '
                                                                      'message include?',
                                                                      'A clear description of exactly what '
                                                                      'is wrong, often including the invalid '
                                                                      'value itself.',
                                                                      'A message naming the exact invalid '
                                                                      'value is far more actionable than a '
                                                                      "bare 'invalid input'."),
                                                                     ('Should a validation function return '
                                                                      'the value when it is valid?',
                                                                      'Often yes, so the caller can use the '
                                                                      'function inline wherever the value is '
                                                                      'needed.',
                                                                      'Returning the validated value lets '
                                                                      'code write result = validate_age(age) '
                                                                      'and continue using result '
                                                                      'immediately.'),
                                                                     ('What is the difference between '
                                                                      "validating a value's type and "
                                                                      'validating its range?',
                                                                      'Type validation checks what kind of '
                                                                      'value it is; range validation checks '
                                                                      'whether an otherwise correctly typed '
                                                                      'value falls within acceptable bounds.',
                                                                      'isinstance(age, int) checks type, '
                                                                      'while age < 0 or age > 120 checks '
                                                                      'range, and they are conventionally '
                                                                      'reported with different exception '
                                                                      'types.'),
                                                                     ('How would you combine several error '
                                                                      'messages into one exception?',
                                                                      'Collect them in a list and join them '
                                                                      'into a single string passed to one '
                                                                      'raised exception.',
                                                                      'Joining several short messages with a '
                                                                      'separator is a common way to combine '
                                                                      'them into one readable exception '
                                                                      'message.'),
                                                                     ('What happens if validate_profile '
                                                                      'raises nothing?',
                                                                      'It means no problems were found, '
                                                                      'since the errors list stayed empty.',
                                                                      'The function only raises if errors is '
                                                                      'non-empty; an empty list after all '
                                                                      'checks means the input passed '
                                                                      'validation.'),
                                                                     ('Why might a backend still validate '
                                                                      'input even if the frontend already '
                                                                      'validates it?',
                                                                      'Because frontend validation can be '
                                                                      'bypassed, and the backend must remain '
                                                                      'the authoritative source of truth.',
                                                                      'Trusting only client-side validation '
                                                                      'would let a malicious or buggy client '
                                                                      'send invalid data directly to the '
                                                                      'backend.'),
                                                                     ('What is a drawback of raising on the '
                                                                      'very first validation failure instead '
                                                                      'of collecting all of them?',
                                                                      'The user may need to fix and resubmit '
                                                                      'several times, discovering one '
                                                                      'problem per attempt.',
                                                                      'Collecting all failures up front, '
                                                                      'when practical, generally gives the '
                                                                      'caller a better experience.'),
                                                                     ('Is it acceptable for a validation '
                                                                      'function to silently fix invalid '
                                                                      'input instead of raising?',
                                                                      'Sometimes, but raising a clear '
                                                                      'exception is usually preferred when '
                                                                      'the input is genuinely invalid rather '
                                                                      'than merely messy.',
                                                                      "Silently 'fixing' bad input can hide "
                                                                      'a real bug or a malicious attempt, '
                                                                      'whereas raising surfaces the problem '
                                                                      'immediately.'),
                                                                     ('What does the condition not '
                                                                      'name.strip() check?',
                                                                      'Whether the name is blank or contains '
                                                                      'only whitespace.',
                                                                      'strip() removes leading and trailing '
                                                                      'whitespace, so an empty result after '
                                                                      'stripping means the name had no real '
                                                                      'content.'),
                                                                     ("Why check for an '@' character as a "
                                                                      'very basic email validation?',
                                                                      'It is a minimal sanity check, not a '
                                                                      'complete email format validator.',
                                                                      'A real application typically uses a '
                                                                      'more thorough validation approach, '
                                                                      'such as a regular expression, in '
                                                                      'addition to this basic check.')],
                                                      'exercises': [("Validate a password's length",
                                                                     'Write a function that raises '
                                                                     'ValueError with a clear message if a '
                                                                     'password is shorter than eight '
                                                                     'characters, and returns the password '
                                                                     'unchanged if it is valid.',
                                                                     ["Check the password's length",
                                                                      'Raise ValueError with a message '
                                                                      'naming the required minimum length',
                                                                      'Return the password unchanged when it '
                                                                      'is valid'],
                                                                     'longenough\n'
                                                                     'password must be at least 8 characters '
                                                                     'long',
                                                                     'def validate_password(password):\n'
                                                                     '    if len(password) < 8:\n'
                                                                     '        raise ValueError("password '
                                                                     'must be at least 8 characters long")\n'
                                                                     '    return password\n'
                                                                     '\n'
                                                                     'print(validate_password("longenough"))\n'
                                                                     'try:\n'
                                                                     '    validate_password("short")\n'
                                                                     'except ValueError as exc:\n'
                                                                     '    print(exc)'),
                                                                    ('Validate type and range together',
                                                                     'Write a function that validates a '
                                                                     'quantity is both an integer and '
                                                                     'positive, raising TypeError for the '
                                                                     'wrong type and ValueError for a '
                                                                     'non-positive value, and print the '
                                                                     'results for a valid and two invalid '
                                                                     'inputs.',
                                                                     ['Raise TypeError when the value is not '
                                                                      'an integer',
                                                                      'Raise ValueError when the integer is '
                                                                      'zero or negative',
                                                                      'Return the quantity unchanged when '
                                                                      'valid'],
                                                                     '5\n'
                                                                     'quantity must be positive\n'
                                                                     'quantity must be an integer',
                                                                     'def validate_quantity(value):\n'
                                                                     '    if not isinstance(value, int):\n'
                                                                     '        raise TypeError("quantity must '
                                                                     'be an integer")\n'
                                                                     '    if value <= 0:\n'
                                                                     '        raise ValueError("quantity '
                                                                     'must be positive")\n'
                                                                     '    return value\n'
                                                                     '\n'
                                                                     'print(validate_quantity(5))\n'
                                                                     'try:\n'
                                                                     '    validate_quantity(-3)\n'
                                                                     'except ValueError as exc:\n'
                                                                     '    print(exc)\n'
                                                                     'try:\n'
                                                                     '    validate_quantity("5")\n'
                                                                     'except TypeError as exc:\n'
                                                                     '    print(exc)'),
                                                                    ('Collect multiple validation errors for '
                                                                     'a form',
                                                                     'Write a function that validates a '
                                                                     "signup form's username, age, and email "
                                                                     'together, collecting every failure '
                                                                     'into one combined error message '
                                                                     'instead of stopping at the first one.',
                                                                     ['Collect failures in a list',
                                                                      'Join all failures into one ValueError '
                                                                      'message if any exist',
                                                                      'Demonstrate the combined message for '
                                                                      'multiple simultaneous failures'],
                                                                     'username must be at least 3 characters '
                                                                     '| age must be at least 13 | email must '
                                                                     "contain '@'",
                                                                     'def validate_signup(username, age, '
                                                                     'email):\n'
                                                                     '    problems = []\n'
                                                                     '    if len(username) < 3:\n'
                                                                     '        problems.append("username must '
                                                                     'be at least 3 characters")\n'
                                                                     '    if age < 13:\n'
                                                                     '        problems.append("age must be '
                                                                     'at least 13")\n'
                                                                     '    if "@" not in email:\n'
                                                                     '        problems.append("email must '
                                                                     'contain \'@\'")\n'
                                                                     '    if problems:\n'
                                                                     '        raise ValueError(" | '
                                                                     '".join(problems))\n'
                                                                     '    return "signup accepted"\n'
                                                                     '\n'
                                                                     'try:\n'
                                                                     '    validate_signup("ab", 10, '
                                                                     '"bad-email")\n'
                                                                     'except ValueError as exc:\n'
                                                                     '    print(exc)')],
                                                      'mcqs': [('Which exception is conventionally raised '
                                                                'for a value with the correct type but an '
                                                                'unacceptable value?',
                                                                '',
                                                                'ValueError',
                                                                ['TypeError', 'KeyError', 'AttributeError'],
                                                                "ValueError signals that a value's type was "
                                                                'acceptable but its actual value was not.'),
                                                               ('Which exception is conventionally raised '
                                                                'for a value of the wrong type entirely?',
                                                                '',
                                                                'TypeError',
                                                                ['ValueError', 'IndexError', 'NameError'],
                                                                'TypeError signals that an operation '
                                                                'received a value of an unexpected type.'),
                                                               ('Why validate input as early as possible?',
                                                                '',
                                                                'So errors are reported close to their true '
                                                                'cause instead of failing confusingly later',
                                                                ['Because Python requires all validation at '
                                                                 'the start of a file',
                                                                 'To make the program run faster',
                                                                 'Because later validation is always a '
                                                                 'syntax error'],
                                                                'Early validation keeps failures close to '
                                                                'the actual bad input, making them easier to '
                                                                'trace and fix.'),
                                                               ('What is an advantage of collecting all '
                                                                'validation errors instead of stopping at '
                                                                'the first one?',
                                                                '',
                                                                'The caller can see and fix every problem at '
                                                                'once',
                                                                ['It is the only way Python allows '
                                                                 'validation',
                                                                 'It automatically retries the operation',
                                                                 'It disables exception propagation'],
                                                                'Collecting every failure avoids forcing the '
                                                                'caller through repeated single-error '
                                                                'submissions.'),
                                                               ('What should a good validation error message '
                                                                'typically include?',
                                                                '',
                                                                'A clear description of exactly what is '
                                                                'wrong, often with the invalid value',
                                                                ["Only the word 'Error'",
                                                                 'The full source code of the function',
                                                                 'A randomly generated error code'],
                                                                'Specific, descriptive messages are far more '
                                                                'actionable than vague or generic ones.'),
                                                               ('Why might a backend validate input even if '
                                                                'a frontend already does?',
                                                                '',
                                                                'Because frontend validation can be bypassed '
                                                                'and the backend must remain authoritative',
                                                                ['Because frontend validation is always '
                                                                 'wrong',
                                                                 'Because Python cannot trust any string '
                                                                 'input',
                                                                 'Because backend validation is required by '
                                                                 'every programming language'],
                                                                'A backend cannot assume all requests came '
                                                                'through the validating frontend, so it must '
                                                                'validate independently.'),
                                                               ('What does joining a list of error strings '
                                                                'with a separator typically produce?',
                                                                '',
                                                                'One combined string listing all of the '
                                                                'errors, separated as specified',
                                                                ['A list of exception objects',
                                                                 'A single randomly chosen error',
                                                                 'A syntax error'],
                                                                'str.join combines multiple strings into '
                                                                'one, using the given separator between each '
                                                                'item.'),
                                                               ('What does isinstance(value, int) check '
                                                                'during validation?',
                                                                '',
                                                                'Whether value is an integer (or subclass of '
                                                                'int)',
                                                                ['Whether value is a positive number',
                                                                 'Whether value is a string',
                                                                 'Whether value equals exactly the number 1'],
                                                                "isinstance checks a value's type, "
                                                                'independent of its magnitude or sign.'),
                                                               ("Is silently 'fixing' invalid input instead "
                                                                'of raising always the best approach?',
                                                                '',
                                                                'No, raising a clear exception is usually '
                                                                'preferred so real problems are not hidden',
                                                                ['Yes, silently fixing data is always '
                                                                 'correct',
                                                                 'Yes, but only for numeric input',
                                                                 'No, Python forbids silently modifying '
                                                                 'input'],
                                                                'Silently altering invalid input can mask '
                                                                'bugs or malicious data instead of surfacing '
                                                                'the problem.'),
                                                               ('What is a minimal, basic check often used '
                                                                '(though incomplete) for email-like input?',
                                                                '',
                                                                "Checking that '@' is present in the string",
                                                                ['Checking that the string has exactly 10 '
                                                                 'characters',
                                                                 'Checking that the string contains no '
                                                                 'letters',
                                                                 'Checking that the string is entirely '
                                                                 'uppercase'],
                                                                "A simple '@' membership check is a minimal "
                                                                'sanity check, not a complete email format '
                                                                'validator.')]}}}
