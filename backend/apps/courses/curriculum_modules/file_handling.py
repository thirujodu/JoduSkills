"""Module #14: File Handling. 5 topics, authored and subprocess-verified."""

MODULE = {'slug': 'file-handling',
 'title': 'File Handling',
 'description': 'Read and write text files safely using the with statement and file modes.',
 'number': 14,
 'tier': 'INTERMEDIATE',
 'topics': {'reading-and-writing-files': {'title': 'Reading and Writing Files',
                                          'introduction': 'Programs often need to persist data between runs. '
                                                          'This lesson opens, reads, and writes text files '
                                                          'safely using the with statement, which closes the '
                                                          'file automatically even if an error occurs inside '
                                                          'the block.',
                                          'definition': 'File handling is the set of operations, opening, '
                                                        'reading, writing, and closing, that let a Python '
                                                        'program persist or retrieve data stored in a file '
                                                        'on disk.',
                                          'objectives': ['Open a file for reading or writing using the with '
                                                         'statement.',
                                                         "Read a file's entire contents or iterate over its "
                                                         'lines.',
                                                         'Write and append text to a file.',
                                                         'Explain why the with statement is preferred over '
                                                         'manual open and close calls.'],
                                          'syntax': 'with open(path, mode) as handle: opens a file and '
                                                    'guarantees it closes when the block exits. Common modes '
                                                    "are 'r' for reading, 'w' for writing (overwrites), and "
                                                    "'a' for appending.",
                                          'real_world': 'Configuration files, exported reports, and log '
                                                        'files are commonly read and written using these '
                                                        'same file-handling patterns in real applications.',
                                          'common_mistake': "Opening a file with mode 'w' erases its "
                                                            "existing contents immediately; use 'a' to "
                                                            'append or read the file first if existing '
                                                            'content must be preserved.',
                                          'best_practices': 'Always open files with the with statement so '
                                                            'they close automatically, choose the narrowest '
                                                            "mode ('r', 'w', or 'a') that matches the "
                                                            'intent, and wrap a read that depends on an '
                                                            'external file in try/except FileNotFoundError.',
                                          'note': "The with statement calls the file's close() method "
                                                  'automatically, even if an exception is raised inside the '
                                                  'block, which avoids leaving file handles open.',
                                          'summary': 'Use with open(...) as handle to read and write files '
                                                     "safely. Choose 'r', 'w', or 'a' deliberately, since "
                                                     'each mode affects existing file content differently.',
                                          'examples': [('Write and read a text file',
                                                        'import tempfile\n'
                                                        'import os\n'
                                                        '\n'
                                                        'path = tempfile.mktemp()\n'
                                                        'with open(path, "w") as handle:\n'
                                                        '    handle.write("Line one\\n")\n'
                                                        '    handle.write("Line two\\n")\n'
                                                        '\n'
                                                        'with open(path, "r") as handle:\n'
                                                        '    content = handle.read()\n'
                                                        '\n'
                                                        'print(content, end="")\n'
                                                        'os.remove(path)',
                                                        'Line one\nLine two',
                                                        "Mode 'w' creates and writes the file, and read() "
                                                        'returns the entire saved content as one string.'),
                                                       ('Append to an existing file',
                                                        'import tempfile\n'
                                                        'import os\n'
                                                        '\n'
                                                        'path = tempfile.mktemp()\n'
                                                        'with open(path, "w") as handle:\n'
                                                        '    handle.write("First entry\\n")\n'
                                                        '\n'
                                                        'with open(path, "a") as handle:\n'
                                                        '    handle.write("Second entry\\n")\n'
                                                        '\n'
                                                        'with open(path, "r") as handle:\n'
                                                        '    lines = handle.readlines()\n'
                                                        '\n'
                                                        'for line in lines:\n'
                                                        '    print(line.strip())\n'
                                                        '\n'
                                                        'os.remove(path)',
                                                        'First entry\nSecond entry',
                                                        "Mode 'a' adds new content after the existing file "
                                                        'content instead of erasing it.'),
                                                       ('Handle a missing file while reading',
                                                        'import os\n'
                                                        'import tempfile\n'
                                                        'import uuid\n'
                                                        '\n'
                                                        'path = os.path.join(tempfile.gettempdir(), '
                                                        'f"missing-{uuid.uuid4().hex}.txt")\n'
                                                        'try:\n'
                                                        '    with open(path, "r") as handle:\n'
                                                        '        data = handle.read()\n'
                                                        'except FileNotFoundError:\n'
                                                        '    data = ""\n'
                                                        '    print("No existing report found; starting '
                                                        'fresh.")\n'
                                                        '\n'
                                                        'print(f"Report length: {len(data)}")',
                                                        'No existing report found; starting fresh.\n'
                                                        'Report length: 0',
                                                        'Combining try/except with a file read lets a '
                                                        'program fall back to a default instead of '
                                                        'crashing.')],
                                          'interviews': [('What does the with statement guarantee for an '
                                                          'opened file?',
                                                          'It guarantees the file is closed automatically.',
                                                          'Even if an exception occurs inside the block, '
                                                          "Python calls the file's close() method once the "
                                                          'with block exits.'),
                                                         ('Which file mode truncates existing content before '
                                                          'writing?',
                                                          "Mode 'w' truncates the file.",
                                                          "Opening a file with 'w' immediately erases "
                                                          "existing content; use 'a' instead to preserve it "
                                                          'and append new text.'),
                                                         ('Which file mode appends new content without '
                                                          'erasing existing data?',
                                                          "Mode 'a'.",
                                                          'Appending opens the file for writing at its end, '
                                                          'keeping previously written content intact.'),
                                                         ('How do you read an entire file into one string?',
                                                          'Call handle.read() on an open file object.',
                                                          'read() returns the whole remaining content as a '
                                                          'single string, including embedded newline '
                                                          'characters.'),
                                                         ('How do you read a file line by line?',
                                                          'Iterate over the file object or call '
                                                          'handle.readlines().',
                                                          'Iterating over an open file yields one line at a '
                                                          'time, each one still ending with its newline '
                                                          'character.'),
                                                         ('What exception is raised when opening a '
                                                          'nonexistent file for reading?',
                                                          'FileNotFoundError.',
                                                          'Catching FileNotFoundError lets a program react '
                                                          'gracefully instead of crashing when an expected '
                                                          'file is missing.'),
                                                         ('Why is with open(...) preferred over manually '
                                                          'calling open() and close()?',
                                                          'It closes the file automatically, even after an '
                                                          'exception.',
                                                          'A manual close() call can be skipped if an '
                                                          'exception occurs first, leaving the file handle '
                                                          'open; with prevents that.'),
                                                         ('What does handle.write(text) return?',
                                                          'The number of characters written.',
                                                          'write() returns an integer count, which is often '
                                                          'ignored but can be used to verify a write '
                                                          'succeeded as expected.'),
                                                         ('Does print add a trailing newline when printing a '
                                                          'line that already ends in a newline?',
                                                          "Yes, unless end='' is passed.",
                                                          "print's default end is a newline, so a line "
                                                          'already containing its own newline will show an '
                                                          'extra blank line unless stripped or end is '
                                                          'changed.'),
                                                         ('What is the difference between read() and '
                                                          'readlines()?',
                                                          'read() returns the whole file as one string; '
                                                          'readlines() returns a list of lines.',
                                                          'Choosing between them depends on whether the '
                                                          'whole content or line-by-line access is more '
                                                          'convenient for a given task.'),
                                                         ('What happens to unsaved writes if a program '
                                                          'crashes before closing a file opened without '
                                                          'with?',
                                                          'Buffered data may never reach disk.',
                                                          'File output is often buffered, so an abrupt crash '
                                                          'before close() or flush() can lose data that '
                                                          'appears written but was not yet flushed.'),
                                                         ('How should you update a file without deleting '
                                                          'existing entries you want to keep?',
                                                          'Read the current content first, then write the '
                                                          'combined result.',
                                                          "Writing with mode 'w' replaces the whole file, so "
                                                          'preserving existing entries requires reading them '
                                                          'first and recombining them before writing.'),
                                                         ('What type of object does open() return?',
                                                          'A file object, also called a file handle.',
                                                          'The returned handle supports methods such as '
                                                          'read(), write(), and readline(), and is also an '
                                                          'iterable of lines.'),
                                                         ('Why combine a file read with try/except in real '
                                                          'programs?',
                                                          'Because the file might be missing, locked, or '
                                                          'unreadable.',
                                                          'Catching FileNotFoundError or a similar error '
                                                          'lets the program report the specific failure '
                                                          'instead of stopping unexpectedly.'),
                                                         ('What does strip() do when printing lines read '
                                                          'from a file?',
                                                          'It removes leading and trailing whitespace, '
                                                          'including the trailing newline.',
                                                          'Each line read by readlines() keeps its newline '
                                                          'character, so strip() avoids an extra blank line '
                                                          'when printed.')],
                                          'exercises': [('Write and reload a greeting file',
                                                         'Write a function that writes a greeting to a '
                                                         'temporary file, then reads it back and returns the '
                                                         'exact text that was written.',
                                                         ['Use with open(...) for both writing and reading',
                                                          'Return the text read back from the file',
                                                          'Clean up the temporary file after use'],
                                                         'Hello, file!',
                                                         'import tempfile\n'
                                                         'import os\n'
                                                         '\n'
                                                         'def round_trip_greeting(message):\n'
                                                         '    path = tempfile.mktemp()\n'
                                                         '    with open(path, "w") as handle:\n'
                                                         '        handle.write(message)\n'
                                                         '    with open(path, "r") as handle:\n'
                                                         '        result = handle.read()\n'
                                                         '    os.remove(path)\n'
                                                         '    return result\n'
                                                         '\n'
                                                         'print(round_trip_greeting("Hello, file!"))'),
                                                        ('Append log entries',
                                                         'Write a function that appends a short log message '
                                                         'to a file across two separate calls and then '
                                                         'prints every stored line.',
                                                         ['Open the file in append mode for each log call',
                                                          'Read all lines back after both calls',
                                                          'Print one line per log entry'],
                                                         'Started process\nProcess completed',
                                                         'import tempfile\n'
                                                         'import os\n'
                                                         '\n'
                                                         'def append_log(path, message):\n'
                                                         '    with open(path, "a") as handle:\n'
                                                         '        handle.write(message + "\\n")\n'
                                                         '\n'
                                                         'log_path = tempfile.mktemp()\n'
                                                         'append_log(log_path, "Started process")\n'
                                                         'append_log(log_path, "Process completed")\n'
                                                         '\n'
                                                         'with open(log_path, "r") as handle:\n'
                                                         '    for line in handle:\n'
                                                         '        print(line.strip())\n'
                                                         '\n'
                                                         'os.remove(log_path)'),
                                                        ('Handle a missing input file',
                                                         'Write a function that tries to read a report file '
                                                         'and returns a default message instead of crashing '
                                                         'when the file does not exist.',
                                                         ['Catch FileNotFoundError specifically',
                                                          'Return a default string when the file is missing',
                                                          'Do not create the missing file as a side effect'],
                                                         'No report available',
                                                         'import os\n'
                                                         'import tempfile\n'
                                                         'import uuid\n'
                                                         '\n'
                                                         'def read_report(path):\n'
                                                         '    try:\n'
                                                         '        with open(path, "r") as handle:\n'
                                                         '            return handle.read()\n'
                                                         '    except FileNotFoundError:\n'
                                                         '        return "No report available"\n'
                                                         '\n'
                                                         'missing_path = os.path.join(tempfile.gettempdir(), '
                                                         'f"report-{uuid.uuid4().hex}.txt")\n'
                                                         'print(read_report(missing_path))')],
                                          'mcqs': [('Which statement automatically closes a file even if an '
                                                    'exception occurs?',
                                                    '',
                                                    'with open(path) as handle:',
                                                    ['open(path).read()',
                                                     'file.close(path)',
                                                     'import open as handle'],
                                                    "The with statement's context manager calls close() when "
                                                    'the block exits, whether or not an exception occurred.'),
                                                   ('Which file mode erases existing file content before '
                                                    'writing?',
                                                    '',
                                                    "'w'",
                                                    ["'a'", "'r'", "'x+'"],
                                                    "Mode 'w' truncates the file immediately upon opening, "
                                                    'discarding any previous content.'),
                                                   ('Which file mode adds new content to the end of an '
                                                    'existing file?',
                                                    '',
                                                    "'a'",
                                                    ["'w'", "'r'", "'rb'"],
                                                    'Append mode opens the file for writing at its current '
                                                    'end, preserving earlier content.'),
                                                   ('What exception is raised when reading a file that does '
                                                    'not exist?',
                                                    '',
                                                    'FileNotFoundError',
                                                    ['ValueError', 'KeyError', 'ImportError'],
                                                    'Python raises FileNotFoundError specifically when the '
                                                    'requested path cannot be located for reading.'),
                                                   ('What does handle.read() return?',
                                                    '',
                                                    "The file's entire remaining content as one string",
                                                    ['Only the first line of the file',
                                                     'A list of file names',
                                                     'The number of bytes written'],
                                                    'read() consumes and returns everything remaining in the '
                                                    'file as a single string value.'),
                                                   ('What does handle.readlines() return?',
                                                    '',
                                                    "A list of the file's lines, each ending in its newline",
                                                    ['A single string with no newlines',
                                                     'A count of lines in the file',
                                                     'A generator that cannot be iterated'],
                                                    'readlines() loads every line into a list, each entry '
                                                    'including its trailing newline character.'),
                                                   ('Why is with open(...) safer than calling open() without '
                                                    'a context manager?',
                                                    '',
                                                    'It guarantees the file closes even if the code raises '
                                                    'an exception',
                                                    ['It makes file reads faster',
                                                     'It automatically retries a failed read',
                                                     'It prevents FileNotFoundError from ever occurring'],
                                                    'A manual close() call can be skipped when an exception '
                                                    'interrupts execution, but with always closes the handle '
                                                    'on exit.'),
                                                   ('What should strip() remove from a line read via '
                                                    'readlines()?',
                                                    '',
                                                    'Leading and trailing whitespace, including the newline',
                                                    ['Every space inside the line',
                                                     'The first character only',
                                                     'Nothing; strip() only works on numbers'],
                                                    'strip() trims whitespace from both ends of a string, '
                                                    'which removes the trailing newline kept by '
                                                    'readlines().'),
                                                   ('Which approach safely reads a file that might not '
                                                    'exist?',
                                                    '',
                                                    'Wrap the open and read calls in try/except '
                                                    'FileNotFoundError',
                                                    ["Always use mode 'w' before reading",
                                                     'Ignore the possibility entirely',
                                                     'Delete the file first to avoid conflicts'],
                                                    'Catching FileNotFoundError lets a program supply a '
                                                    'fallback instead of crashing when a file is absent.'),
                                                   ("What happens to file content written with mode 'w' on a "
                                                    'second run of the same script?',
                                                    '',
                                                    'It is overwritten, replacing the previous content',
                                                    ['It is appended after the previous content',
                                                     'It raises an error automatically',
                                                     'It merges byte-by-byte with the old content'],
                                                    "Each open() call using mode 'w' truncates the file "
                                                    'first, so previous content from an earlier run does not '
                                                    'remain.')]},
            'file-paths-with-pathlib': {'title': 'Working with File Paths Using pathlib',
                                        'introduction': 'pathlib represents file system paths as objects '
                                                        'instead of plain strings, making path building, '
                                                        'inspection, and manipulation clearer and less '
                                                        'error-prone than manual string concatenation. This '
                                                        'lesson builds and inspects paths with pathlib.Path.',
                                        'definition': 'pathlib.Path is an object-oriented representation of '
                                                      'a filesystem path, supporting operators and methods '
                                                      '(like / for joining, .name, .suffix, and .exists()) '
                                                      'instead of manual string formatting.',
                                        'objectives': ['Create a Path object and join path segments using '
                                                       'the / operator.',
                                                       "Inspect a path's name, parent, and suffix.",
                                                       'Check whether a path exists and whether it is a file '
                                                       'or directory.',
                                                       'Explain an advantage of pathlib over manual '
                                                       'string-based path building.'],
                                        'syntax': "from pathlib import Path; Path('folder') / 'file.txt' "
                                                  'joins segments; path.name, path.parent, and path.suffix '
                                                  'inspect parts; path.exists(), path.is_file(), and '
                                                  'path.is_dir() check the filesystem.',
                                        'real_world': 'Cross-platform tools use pathlib so the same code '
                                                      'correctly builds paths on both Windows and Unix-like '
                                                      'systems without manually choosing a path separator.',
                                        'common_mistake': 'Treating a Path object like a plain string '
                                                          'everywhere (for example, concatenating with + '
                                                          "instead of /) loses pathlib's cross-platform "
                                                          'path-joining behavior and can produce an invalid '
                                                          'path.',
                                        'best_practices': 'Use the / operator to join path segments, use '
                                                          'Path methods (.exists(), .is_file(), .suffix) '
                                                          'instead of manual string parsing, and convert to '
                                                          'str() only at the boundary where a plain string '
                                                          'is genuinely required.',
                                        'note': "Path('a') / 'b' produces a new Path object; it does not "
                                                'modify the original Path in place, since Path objects are '
                                                'immutable.',
                                        'summary': 'pathlib.Path represents paths as objects. Join segments '
                                                   'with /, inspect parts with .name/.parent/.suffix, and '
                                                   'check the filesystem with '
                                                   '.exists()/.is_file()/.is_dir(), instead of manual '
                                                   'string-based path building.',
                                        'examples': [('Join path segments and inspect parts',
                                                      'from pathlib import Path\n'
                                                      '\n'
                                                      'report_path = Path("reports") / "2024" / '
                                                      '"summary.txt"\n'
                                                      'print(report_path.name)\n'
                                                      'print(report_path.suffix)\n'
                                                      'print(report_path.parent.name)',
                                                      'summary.txt\n.txt\n2024',
                                                      'The / operator joins segments, while .name, .suffix, '
                                                      "and .parent inspect the resulting path's parts."),
                                                     ('Check existence and type with a temporary file',
                                                      'import tempfile\n'
                                                      'from pathlib import Path\n'
                                                      '\n'
                                                      'temp_path = Path(tempfile.mktemp())\n'
                                                      'temp_path.write_text("hello")\n'
                                                      '\n'
                                                      'print(temp_path.exists())\n'
                                                      'print(temp_path.is_file())\n'
                                                      'print(temp_path.is_dir())\n'
                                                      '\n'
                                                      'temp_path.unlink()',
                                                      'True\nTrue\nFalse',
                                                      'write_text creates the file, after which exists() and '
                                                      'is_file() both report True while is_dir() correctly '
                                                      'reports False.'),
                                                     ('Build a path and read it back',
                                                      'import tempfile\n'
                                                      'from pathlib import Path\n'
                                                      '\n'
                                                      'directory = Path(tempfile.mkdtemp())\n'
                                                      'file_path = directory / "notes.txt"\n'
                                                      'file_path.write_text("Meeting at noon")\n'
                                                      '\n'
                                                      'print(file_path.read_text())\n'
                                                      '\n'
                                                      'file_path.unlink()\n'
                                                      'directory.rmdir()',
                                                      'Meeting at noon',
                                                      "The / operator builds the file's path inside the "
                                                      'temporary directory, and read_text() retrieves its '
                                                      'saved content.')],
                                        'interviews': [('What does pathlib.Path represent?',
                                                        'A filesystem path as an object, instead of a plain '
                                                        'string.',
                                                        'Path objects support operators and methods for '
                                                        'joining and inspecting paths, unlike raw strings.'),
                                                       ('How do you join path segments using pathlib?',
                                                        "With the / operator, such as Path('folder') / "
                                                        "'file.txt'.",
                                                        'The / operator automatically uses the correct path '
                                                        'separator for the current operating system.'),
                                                       ('What does path.name return?',
                                                        'The final component of the path, typically the file '
                                                        'or directory name.',
                                                        'For a path ending in summary.txt, .name returns '
                                                        "'summary.txt'."),
                                                       ('What does path.suffix return?',
                                                        'The file extension, including the leading dot.',
                                                        'For a path ending in summary.txt, .suffix returns '
                                                        "'.txt'."),
                                                       ('What does path.parent return?',
                                                        'A new Path representing the containing directory.',
                                                        "Path('reports/2024/summary.txt').parent is "
                                                        "Path('reports/2024')."),
                                                       ('What does path.exists() check?',
                                                        'Whether the path currently refers to something on '
                                                        'the filesystem.',
                                                        'It returns True whether the path is a file, a '
                                                        'directory, or another kind of filesystem entry that '
                                                        'exists.'),
                                                       ('How do you distinguish a file from a directory '
                                                        'using pathlib?',
                                                        'Use path.is_file() or path.is_dir().',
                                                        'Both return False if the path does not exist at '
                                                        'all, in addition to correctly distinguishing files '
                                                        'from directories when it does.'),
                                                       ('How do you write text to a file using pathlib?',
                                                        'Call path.write_text(content).',
                                                        'write_text opens the file, writes the given string, '
                                                        'and closes it, without needing a separate with '
                                                        'open(...) block.'),
                                                       ("How do you read a file's text content using "
                                                        'pathlib?',
                                                        'Call path.read_text().',
                                                        'read_text opens the file, reads its entire content '
                                                        'as a string, and closes it automatically.'),
                                                       ('What does path.iterdir() return for a directory?',
                                                        'An iterator of Path objects for each entry directly '
                                                        'inside that directory.',
                                                        'iterdir does not recurse into subdirectories; it '
                                                        'only lists the immediate contents.'),
                                                       ('Is a pathlib.Path object mutable?',
                                                        'No, Path objects are immutable; operations like / '
                                                        'return a new Path.',
                                                        "Path('a') / 'b' creates and returns a brand-new "
                                                        'Path object rather than modifying the original in '
                                                        'place.'),
                                                       ('Why is pathlib generally preferred over manual '
                                                        'string concatenation for paths?',
                                                        'It automatically handles OS-specific separators and '
                                                        'provides clear, well-tested methods for common path '
                                                        'tasks.',
                                                        'Manual string concatenation risks subtle '
                                                        "cross-platform bugs that pathlib's / operator "
                                                        'avoids.'),
                                                       ("How would you get a path's string form for a "
                                                        'function that only accepts strings?',
                                                        'Call str(path), or pass the Path object directly '
                                                        'since many APIs now accept Path objects natively.',
                                                        'Most modern standard library functions accept Path '
                                                        'objects directly, but str(path) remains available '
                                                        'for older APIs that expect a plain string.'),
                                                       ('What happens if you call .suffix on a path with no '
                                                        'file extension?',
                                                        'It returns an empty string.',
                                                        "For a path like Path('reports'), .suffix is '' "
                                                        'since there is no dot-separated extension.'),
                                                       ('How would you delete a file using pathlib?',
                                                        'Call path.unlink().',
                                                        'unlink() removes the file the path refers to; '
                                                        'calling it on a path that does not exist raises '
                                                        'FileNotFoundError unless missing_ok=True is '
                                                        'passed.')],
                                        'exercises': [("Inspect a constructed path's parts",
                                                       "Build a Path for a file named 'invoice.pdf' inside a "
                                                       "'billing' directory using the / operator, then print "
                                                       "its name, suffix, and parent's name.",
                                                       ['Use the / operator to join the directory and '
                                                        'filename',
                                                        "Print the path's name and suffix",
                                                        "Print the parent directory's name"],
                                                       'invoice.pdf\n.pdf\nbilling',
                                                       'from pathlib import Path\n'
                                                       '\n'
                                                       'invoice_path = Path("billing") / "invoice.pdf"\n'
                                                       'print(invoice_path.name)\n'
                                                       'print(invoice_path.suffix)\n'
                                                       'print(invoice_path.parent.name)'),
                                                      ('Write, check, and read a temporary file with pathlib',
                                                       'Create a temporary file using pathlib, write text to '
                                                       'it, confirm it exists as a file, read the text back, '
                                                       'and clean it up.',
                                                       ['Use Path.write_text to create the file',
                                                        'Use Path.exists and Path.is_file to confirm it',
                                                        'Use Path.read_text to read the content back, then '
                                                        'delete the file'],
                                                       'True\npathlib makes this easy',
                                                       'import tempfile\n'
                                                       'from pathlib import Path\n'
                                                       '\n'
                                                       'path = Path(tempfile.mktemp())\n'
                                                       'path.write_text("pathlib makes this easy")\n'
                                                       'print(path.exists() and path.is_file())\n'
                                                       'print(path.read_text())\n'
                                                       'path.unlink()'),
                                                      ('List files in a temporary directory',
                                                       'Create a temporary directory containing two files, '
                                                       "list their names using pathlib's iterdir, and print "
                                                       'the sorted list of names.',
                                                       ['Create a temporary directory with two files inside '
                                                        'it',
                                                        'Use Path.iterdir to list its contents',
                                                        'Print the sorted list of file names'],
                                                       "['a.txt', 'b.txt']",
                                                       'import tempfile\n'
                                                       'import shutil\n'
                                                       'from pathlib import Path\n'
                                                       '\n'
                                                       'directory = Path(tempfile.mkdtemp())\n'
                                                       '(directory / "b.txt").write_text("second")\n'
                                                       '(directory / "a.txt").write_text("first")\n'
                                                       '\n'
                                                       'names = sorted(entry.name for entry in '
                                                       'directory.iterdir())\n'
                                                       'print(names)\n'
                                                       '\n'
                                                       'shutil.rmtree(directory)')],
                                        'mcqs': [('What operator does pathlib use to join path segments?',
                                                  '',
                                                  '/',
                                                  ['+', '&', '%'],
                                                  'The / operator is overloaded by Path to join segments '
                                                  'using the correct separator for the current OS.'),
                                                 ('What does path.name return for a path ending in '
                                                  "'summary.txt'?",
                                                  '',
                                                  "'summary.txt'",
                                                  ["'reports'", "'2024'", "'.txt'"],
                                                  'name returns the final component of the path, which is '
                                                  'the file name here.'),
                                                 ('What does path.suffix return for a path ending in '
                                                  "'summary.txt'?",
                                                  '',
                                                  "'.txt'",
                                                  ["'summary'", "'txt'", "''"],
                                                  'suffix returns the file extension including its leading '
                                                  'dot.'),
                                                 ('Which method checks whether a path refers to a file (not '
                                                  'a directory)?',
                                                  '',
                                                  'path.is_file()',
                                                  ['path.is_dir()', 'path.exists_file()', 'path.file()'],
                                                  'is_file() returns True only when the path exists and '
                                                  'refers to a regular file.'),
                                                 ('Which method writes a string directly to a file using '
                                                  'pathlib?',
                                                  '',
                                                  'path.write_text(content)',
                                                  ['path.save(content)',
                                                   'path.dump(content)',
                                                   'path.append(content)'],
                                                  'write_text opens, writes, and closes the file in one '
                                                  'call.'),
                                                 ('What does path.iterdir() do?',
                                                  '',
                                                  'Returns an iterator over the immediate contents of a '
                                                  'directory',
                                                  ['Recursively lists every file in every subdirectory',
                                                   'Deletes every file in the directory',
                                                   "Returns only the directory's own name"],
                                                  'iterdir lists only the direct children of a directory, '
                                                  'not nested subdirectory contents.'),
                                                 ('Is a Path object mutable?',
                                                  '',
                                                  'No, Path objects are immutable',
                                                  ['Yes, / modifies the Path in place',
                                                   'Only on Windows',
                                                   'Only directories are mutable, not files'],
                                                  'Operations like / return a new Path object rather than '
                                                  'changing the existing one.'),
                                                 ('What is a key advantage of pathlib over manual '
                                                  'string-based path building?',
                                                  '',
                                                  'It automatically uses the correct path separator for the '
                                                  'current operating system',
                                                  ['It makes file I/O faster',
                                                   'It removes the need to ever check if a file exists',
                                                   'It encrypts file paths automatically'],
                                                  "pathlib's / operator and methods abstract away "
                                                  'OS-specific path separator differences.'),
                                                 ('What does path.parent return?',
                                                  '',
                                                  'A new Path representing the containing directory',
                                                  ["The file's contents as a string",
                                                   "The file's extension",
                                                   'A boolean indicating existence'],
                                                  'parent gives the directory that directly contains the '
                                                  'given path.'),
                                                 ('What does path.exists() return for a path that does not '
                                                  'correspond to anything on disk?',
                                                  '',
                                                  'False',
                                                  ['True', 'None', 'It raises an exception'],
                                                  'exists() simply reports whether the path currently refers '
                                                  'to something on the filesystem, returning False if '
                                                  'not.')]},
            'binary-files-and-buffered-io': {'title': 'Binary Files and Buffered I/O',
                                             'introduction': 'Not all files are text; images, executables, '
                                                             'and many data formats are binary. This lesson '
                                                             'opens files in binary mode, reads and writes '
                                                             'raw bytes, and introduces buffering, which '
                                                             'batches I/O operations for efficiency.',
                                             'definition': "Binary mode ('rb'/'wb') reads and writes a "
                                                           "file's raw bytes without text decoding/encoding; "
                                                           'buffering is the technique of accumulating data '
                                                           'in memory before performing a less frequent, '
                                                           'larger read or write to the underlying file.',
                                             'objectives': ['Open a file in binary mode and read or write '
                                                            'bytes objects.',
                                                            'Explain the difference between text mode and '
                                                            'binary mode file access.',
                                                            'Describe how buffering reduces the number of '
                                                            'actual disk operations.',
                                                            'Read a binary file in fixed-size chunks using a '
                                                            'loop.'],
                                             'syntax': "open(path, 'rb') opens for binary reading; "
                                                       "open(path, 'wb') opens for binary writing. Binary "
                                                       "mode reads/writes bytes objects, such as b'hello', "
                                                       'instead of str.',
                                             'real_world': 'Image processing libraries, binary data formats '
                                                           '(like compiled files or custom protocols), and '
                                                           'network byte streams are handled with binary '
                                                           'file I/O, not text mode.',
                                             'common_mistake': 'Opening a binary file in text mode (or vice '
                                                               'versa) raises a TypeError, such as writing a '
                                                               'bytes object to a file opened in text mode, '
                                                               'or writing a str to a file opened in binary '
                                                               'mode.',
                                             'best_practices': "Choose binary mode ('rb'/'wb') for non-text "
                                                               "data, text mode ('r'/'w') for genuinely "
                                                               "textual data, and let Python's default "
                                                               'buffering handle efficiency unless there is '
                                                               'a specific, measured reason to change it.',
                                             'note': "Python's default buffered I/O accumulates writes in "
                                                     'memory and flushes them to disk in larger chunks, '
                                                     'which is normally far more efficient than writing one '
                                                     'byte at a time.',
                                             'summary': "Use 'rb'/'wb' modes and bytes objects for binary "
                                                        'data, keep text mode for genuinely textual data, '
                                                        "and rely on Python's default buffering for "
                                                        'efficient I/O unless a specific need requires '
                                                        'tuning it.',
                                             'examples': [('Write and read raw bytes',
                                                           'import tempfile\n'
                                                           'import os\n'
                                                           '\n'
                                                           'path = tempfile.mktemp()\n'
                                                           'with open(path, "wb") as handle:\n'
                                                           '    handle.write(b"\\x00\\x01\\x02hello")\n'
                                                           '\n'
                                                           'with open(path, "rb") as handle:\n'
                                                           '    data = handle.read()\n'
                                                           '\n'
                                                           'print(data)\n'
                                                           'print(len(data))\n'
                                                           'os.remove(path)',
                                                           "b'\\x00\\x01\\x02hello'\n8",
                                                           'Binary mode reads return a bytes object whose '
                                                           'repr shows each raw byte, including the '
                                                           'non-printable ones as hex escapes.'),
                                                          ('Mixing text and bytes raises TypeError',
                                                           'import tempfile\n'
                                                           'import os\n'
                                                           '\n'
                                                           'path = tempfile.mktemp()\n'
                                                           'try:\n'
                                                           '    with open(path, "wb") as handle:\n'
                                                           '        handle.write("not bytes")\n'
                                                           'except TypeError:\n'
                                                           '    print("TypeError raised as expected")\n'
                                                           '\n'
                                                           'os.remove(path)',
                                                           'TypeError raised as expected',
                                                           'A file opened in binary mode only accepts '
                                                           'bytes-like objects for writing; passing a str '
                                                           'raises TypeError.'),
                                                          ('Read a binary file in fixed-size chunks',
                                                           'import tempfile\n'
                                                           'import os\n'
                                                           '\n'
                                                           'path = tempfile.mktemp()\n'
                                                           'with open(path, "wb") as handle:\n'
                                                           '    handle.write(b"ABCDEFGHIJ")\n'
                                                           '\n'
                                                           'chunks = []\n'
                                                           'with open(path, "rb") as handle:\n'
                                                           '    while True:\n'
                                                           '        chunk = handle.read(4)\n'
                                                           '        if not chunk:\n'
                                                           '            break\n'
                                                           '        chunks.append(chunk)\n'
                                                           '\n'
                                                           'print(chunks)\n'
                                                           'os.remove(path)',
                                                           "[b'ABCD', b'EFGH', b'IJ']",
                                                           'Reading in a loop with a fixed chunk size '
                                                           'processes the file without ever loading more '
                                                           'than one chunk into memory at a time.')],
                                             'interviews': [('What is the difference between text mode and '
                                                             'binary mode file access?',
                                                             'Text mode reads/writes str with '
                                                             'encoding/decoding; binary mode reads/writes '
                                                             'raw bytes with no text conversion.',
                                                             'Binary mode is required for non-text data, '
                                                             'such as images or custom binary formats, where '
                                                             'no character encoding applies.'),
                                                            ('What mode string opens a file for binary '
                                                             'reading?',
                                                             "'rb'.",
                                                             "'rb' reads the file's raw bytes without "
                                                             'attempting to decode them as text.'),
                                                            ('What mode string opens a file for binary '
                                                             'writing?',
                                                             "'wb'.",
                                                             "'wb' writes raw bytes and, like 'w' text mode, "
                                                             'truncates existing content first.'),
                                                            ('What type of object does reading a binary-mode '
                                                             'file return?',
                                                             'A bytes object.',
                                                             "handle.read() on a file opened in 'rb' mode "
                                                             'returns bytes, not str.'),
                                                            ('What happens if you write a str to a file '
                                                             'opened in binary mode?',
                                                             'Python raises a TypeError.',
                                                             'Binary mode files only accept bytes-like '
                                                             'objects for writing, not str, and vice versa '
                                                             'for text mode.'),
                                                            ('What is buffering, in the context of file I/O?',
                                                             'Accumulating data in memory before performing '
                                                             'a less frequent, larger read or write to the '
                                                             'actual file.',
                                                             'Buffering reduces the number of costly '
                                                             'low-level disk operations compared to '
                                                             'performing many tiny reads or writes.'),
                                                            ('Why is writing one byte at a time to disk '
                                                             'generally inefficient?',
                                                             'Each individual disk operation has overhead, '
                                                             'so many tiny operations are slower than fewer '
                                                             'larger ones.',
                                                             "Python's default buffered I/O batches writes "
                                                             'so the underlying system performs fewer, '
                                                             'larger operations instead.'),
                                                            ('How would you read a large binary file without '
                                                             'loading it all into memory at once?',
                                                             'Read it in fixed-size chunks using a loop, '
                                                             'such as handle.read(chunk_size).',
                                                             'Reading in chunks keeps memory usage bounded '
                                                             "regardless of the file's total size."),
                                                            ('What does handle.read(4) do on a binary file '
                                                             'handle?',
                                                             'Reads up to 4 bytes from the current position '
                                                             'and returns them as a bytes object.',
                                                             'Calling it repeatedly advances through the '
                                                             'file, returning progressively later chunks '
                                                             'until an empty bytes object signals the end.'),
                                                            ('How do you know you have reached the end of a '
                                                             'file while reading in a loop?',
                                                             'A read() call returns an empty bytes object '
                                                             '(or empty string in text mode).',
                                                             'An empty result, which is falsy, is the '
                                                             'conventional signal used to break out of a '
                                                             'chunked-reading loop.'),
                                                            ('What is one real-world example of binary file '
                                                             'data?',
                                                             'Image files, such as JPEG or PNG.',
                                                             'Images contain binary pixel and header data '
                                                             'that is not meaningfully interpretable as '
                                                             'text.'),
                                                            ('Can bytes objects be compared with ==, like '
                                                             'strings?',
                                                             'Yes, bytes objects support equality comparison '
                                                             'just like strings do.',
                                                             'original == restored compares the raw byte '
                                                             'sequences for exact equality.'),
                                                            ("What does b'\\\\x00\\\\x01' represent?",
                                                             'A bytes literal containing two raw byte '
                                                             'values, 0 and 1.',
                                                             'The hex escape sequences inside a bytes '
                                                             'literal represent specific byte values.'),
                                                            ('Is buffering something a typical program needs '
                                                             'to manage manually?',
                                                             "Usually not; Python's default buffering is "
                                                             'efficient for most use cases without manual '
                                                             'tuning.',
                                                             'Manual buffering control, such as choosing a '
                                                             'specific buffer size, is only needed for '
                                                             'specialized performance-sensitive scenarios.'),
                                                            ('Why might a protocol or file format be defined '
                                                             'in binary rather than text?',
                                                             'Binary formats can be more compact and '
                                                             'precisely structured than equivalent text '
                                                             'representations.',
                                                             'A fixed binary layout avoids the overhead and '
                                                             'ambiguity of parsing a text representation for '
                                                             'structured data.')],
                                             'exercises': [('Write and verify binary content',
                                                            'Write a small sequence of raw bytes to a '
                                                            'temporary file in binary mode, read it back, '
                                                            'and confirm the read bytes exactly match what '
                                                            'was written.',
                                                            ["Open the file with mode 'wb' to write",
                                                             "Open the file with mode 'rb' to read",
                                                             'Print whether the written and read bytes are '
                                                             'equal'],
                                                            'True',
                                                            'import tempfile\n'
                                                            'import os\n'
                                                            '\n'
                                                            'path = tempfile.mktemp()\n'
                                                            'original = b"\\x01\\x02\\x03"\n'
                                                            'with open(path, "wb") as handle:\n'
                                                            '    handle.write(original)\n'
                                                            '\n'
                                                            'with open(path, "rb") as handle:\n'
                                                            '    restored = handle.read()\n'
                                                            '\n'
                                                            'print(original == restored)\n'
                                                            'os.remove(path)'),
                                                           ('Detect a text/binary mode mismatch',
                                                            'Attempt to write a plain string to a file '
                                                            'opened in binary mode, catch the resulting '
                                                            'TypeError, and print a message confirming the '
                                                            'mismatch was detected.',
                                                            ["Open a file with mode 'wb'",
                                                             'Attempt to write a str, not a bytes object',
                                                             'Catch TypeError and print a confirmation '
                                                             'message'],
                                                            'Mode mismatch detected',
                                                            'import tempfile\n'
                                                            'import os\n'
                                                            '\n'
                                                            'path = tempfile.mktemp()\n'
                                                            'try:\n'
                                                            '    with open(path, "wb") as handle:\n'
                                                            '        handle.write("plain text")\n'
                                                            'except TypeError:\n'
                                                            '    print("Mode mismatch detected")\n'
                                                            '\n'
                                                            'os.remove(path)'),
                                                           ('Read a binary file in fixed-size chunks',
                                                            'Write 9 bytes to a file, then read them back in '
                                                            'chunks of 3 bytes at a time, collecting and '
                                                            'printing the list of chunks.',
                                                            ['Write exactly 9 bytes to the file',
                                                             'Read the file back using a loop with a fixed '
                                                             'chunk size of 3',
                                                             'Print the resulting list of byte chunks'],
                                                            "[b'123', b'456', b'789']",
                                                            'import tempfile\n'
                                                            'import os\n'
                                                            '\n'
                                                            'path = tempfile.mktemp()\n'
                                                            'with open(path, "wb") as handle:\n'
                                                            '    handle.write(b"123456789")\n'
                                                            '\n'
                                                            'chunks = []\n'
                                                            'with open(path, "rb") as handle:\n'
                                                            '    while True:\n'
                                                            '        chunk = handle.read(3)\n'
                                                            '        if not chunk:\n'
                                                            '            break\n'
                                                            '        chunks.append(chunk)\n'
                                                            '\n'
                                                            'print(chunks)\n'
                                                            'os.remove(path)')],
                                             'mcqs': [('Which mode opens a file for binary reading?',
                                                       '',
                                                       "'rb'",
                                                       ["'r'", "'rt'", "'rw'"],
                                                       "'rb' reads the file's raw bytes without text "
                                                       'decoding.'),
                                                      ('What type does reading a file opened in binary mode '
                                                       'return?',
                                                       '',
                                                       'bytes',
                                                       ['str', 'int', 'list'],
                                                       'Binary mode file reads return bytes objects, not '
                                                       'str.'),
                                                      ('What happens when you write a str to a file opened '
                                                       'in binary mode?',
                                                       '',
                                                       'Python raises a TypeError',
                                                       ['Python silently converts it to bytes',
                                                        'The file is deleted',
                                                        'Nothing is written, but no error occurs'],
                                                       'Binary mode only accepts bytes-like objects for '
                                                       'writing; a str raises TypeError.'),
                                                      ('What is buffering in file I/O?',
                                                       '',
                                                       'Accumulating data in memory before performing fewer, '
                                                       'larger actual file operations',
                                                       ['Automatically compressing file contents',
                                                        'Encrypting data before writing',
                                                        'Converting binary data to text'],
                                                       'Buffering batches reads/writes to reduce the number '
                                                       'of costly low-level disk operations.'),
                                                      ('How do you detect the end of a file while reading in '
                                                       'fixed-size chunks?',
                                                       '',
                                                       'A read() call returns an empty bytes object (or '
                                                       'string)',
                                                       ['Python raises StopIteration automatically',
                                                        'The file handle becomes None',
                                                        "You must check the file's size in advance"],
                                                       'An empty result from read() is the conventional '
                                                       'end-of-file signal in a chunked read loop.'),
                                                      ('What does a bytes literal with hex escapes like '
                                                       '\\\\x00 represent?',
                                                       '',
                                                       'Specific raw byte values',
                                                       ["A string containing literal text 'x00'",
                                                        'An integer in hexadecimal form',
                                                        'A syntax error'],
                                                       'Hex escape sequences inside a bytes literal '
                                                       'represent specific byte values.'),
                                                      ('Why might you read a large binary file in chunks '
                                                       'instead of all at once?',
                                                       '',
                                                       'To keep memory usage bounded regardless of the '
                                                       "file's total size",
                                                       ['Because Python cannot read files larger than 1KB',
                                                        'Because binary files cannot be read in one call',
                                                        'Because chunked reads are required by every '
                                                        'operating system'],
                                                       'Reading in fixed-size chunks avoids loading an '
                                                       'entire large file into memory at once.'),
                                                      ('Can two bytes objects be compared for equality with '
                                                       '==?',
                                                       '',
                                                       'Yes, just like strings',
                                                       ['No, bytes objects cannot be compared',
                                                        'Only if they are the same length',
                                                        'Only using a special bytes.equals() method'],
                                                       'bytes supports the standard equality operator, '
                                                       'comparing the underlying byte sequences.'),
                                                      ('Which mode would you use to write raw image data to '
                                                       'a file?',
                                                       '',
                                                       "'wb'",
                                                       ["'w'", "'a'", "'r'"],
                                                       'Binary data such as image bytes must be written '
                                                       'using binary mode, not text mode.'),
                                                      ('Is manual buffer-size tuning typically necessary for '
                                                       'everyday Python file I/O?',
                                                       '',
                                                       "No, Python's default buffering handles most cases "
                                                       'efficiently',
                                                       ['Yes, every file operation requires manual buffer '
                                                        'tuning',
                                                        'Only on Windows',
                                                        'Only for files larger than 1 gigabyte'],
                                                       'Default buffering is sufficient for the vast '
                                                       'majority of programs; manual tuning is reserved for '
                                                       'specialized performance needs.')]},
            'file-modes-seeking-and-appending': {'title': 'File Modes, Seeking, and Appending in Depth',
                                                 'introduction': "Beyond basic read and write, Python's file "
                                                                 'objects support seeking to a specific byte '
                                                                 'position and several additional modes, '
                                                                 'including read/write combinations. This '
                                                                 'lesson explores seek(), tell(), and the '
                                                                 'less common file mode combinations.',
                                                 'definition': "Seeking is moving a file's current "
                                                               'read/write position to a specific byte '
                                                               'offset using seek(offset), and tell() '
                                                               'reports the current position; modes like '
                                                               "'r+' and 'a+' combine reading and writing in "
                                                               'one open file.',
                                                 'objectives': ['Use tell() to find the current position '
                                                                'within an open file.',
                                                                'Use seek() to move to a specific byte '
                                                                'offset before reading or writing.',
                                                                "Explain the difference between 'r+', 'w+', "
                                                                "and 'a+' modes.",
                                                                'Read a specific portion of a file by '
                                                                'seeking before reading.'],
                                                 'syntax': 'handle.tell() returns the current byte offset. '
                                                           'handle.seek(offset) moves to that byte offset '
                                                           "from the start of the file. Mode 'r+' allows "
                                                           "reading and writing without truncating; 'w+' "
                                                           'allows reading and writing but truncates first; '
                                                           "'a+' allows reading and appending.",
                                                 'real_world': 'A log-processing tool might seek to a '
                                                               'remembered byte offset to resume reading a '
                                                               'growing log file from where it previously '
                                                               'left off, instead of re-reading the entire '
                                                               'file.',
                                                 'common_mistake': "Opening a file with 'w+' truncates it "
                                                                   "immediately, just like plain 'w'; using "
                                                                   "'w+' when the intent was to preserve "
                                                                   "existing content (as with 'r+') "
                                                                   'unexpectedly erases that content.',
                                                 'best_practices': "Use 'r+' when you need to both read and "
                                                                   'write without erasing existing content, '
                                                                   "use 'a+' when new writes should always "
                                                                   'go to the end while still allowing '
                                                                   'reads, and track byte offsets with '
                                                                   'tell() when a seek() needs to return to '
                                                                   'a remembered position.',
                                                 'note': 'seek() and tell() operate on byte offsets; for '
                                                         'text-mode files, arbitrary offsets are not always '
                                                         'safe to seek to directly except for values '
                                                         'returned by a prior tell() call.',
                                                 'summary': 'tell() reports the current file position, and '
                                                            "seek() moves to a byte offset. 'r+' "
                                                            "reads/writes without truncating, 'w+' truncates "
                                                            "first, and 'a+' always appends new writes while "
                                                            'still allowing reads.',
                                                 'examples': [('Use tell() while reading',
                                                               'import tempfile\n'
                                                               'import os\n'
                                                               '\n'
                                                               'path = tempfile.mktemp()\n'
                                                               'with open(path, "w") as handle:\n'
                                                               '    handle.write("Hello, World!")\n'
                                                               '\n'
                                                               'with open(path, "r") as handle:\n'
                                                               '    first_five = handle.read(5)\n'
                                                               '    position = handle.tell()\n'
                                                               '\n'
                                                               'print(first_five)\n'
                                                               'print(position)\n'
                                                               'os.remove(path)',
                                                               'Hello\n5',
                                                               'After reading 5 characters, tell() reports '
                                                               'position 5, confirming exactly how far the '
                                                               'read advanced.'),
                                                              ('Seek to a specific position and read from '
                                                               'there',
                                                               'import tempfile\n'
                                                               'import os\n'
                                                               '\n'
                                                               'path = tempfile.mktemp()\n'
                                                               'with open(path, "w") as handle:\n'
                                                               '    handle.write("0123456789")\n'
                                                               '\n'
                                                               'with open(path, "r") as handle:\n'
                                                               '    handle.seek(5)\n'
                                                               '    rest = handle.read()\n'
                                                               '\n'
                                                               'print(rest)\n'
                                                               'os.remove(path)',
                                                               '56789',
                                                               'seek(5) moves the read position to byte '
                                                               'offset 5, so the subsequent read starts from '
                                                               'there instead of the beginning.'),
                                                              ("Use 'r+' to update part of a file without "
                                                               'truncating it',
                                                               'import tempfile\n'
                                                               'import os\n'
                                                               '\n'
                                                               'path = tempfile.mktemp()\n'
                                                               'with open(path, "w") as handle:\n'
                                                               '    handle.write("Hello, World!")\n'
                                                               '\n'
                                                               'with open(path, "r+") as handle:\n'
                                                               '    handle.seek(7)\n'
                                                               '    handle.write("Python")\n'
                                                               '\n'
                                                               'with open(path, "r") as handle:\n'
                                                               '    print(handle.read())\n'
                                                               '\n'
                                                               'os.remove(path)',
                                                               'Hello, Python',
                                                               "'r+' preserves existing content; seeking to "
                                                               'position 7 and writing overwrites exactly '
                                                               'that portion without truncating the rest.')],
                                                 'interviews': [('What does handle.tell() return?',
                                                                 'The current byte offset (position) within '
                                                                 'the open file.',
                                                                 'tell() tells you how far into the file the '
                                                                 'next read or write operation will start '
                                                                 'from.'),
                                                                ('What does handle.seek(offset) do?',
                                                                 "Moves the file's current position to the "
                                                                 'given byte offset from the start of the '
                                                                 'file.',
                                                                 'After seeking, the next read or write '
                                                                 'begins from that new position instead of '
                                                                 'continuing where the previous operation '
                                                                 'left off.'),
                                                                ("What is the difference between 'r+' and "
                                                                 "'w+' modes?",
                                                                 "'r+' reads and writes without truncating "
                                                                 "existing content; 'w+' truncates the file "
                                                                 "first, just like plain 'w'.",
                                                                 "Choosing 'w+' when you meant to preserve "
                                                                 'existing content is a common mistake, '
                                                                 'since it erases the file immediately upon '
                                                                 'opening.'),
                                                                ("What does 'a+' mode allow?",
                                                                 "Reading the file's content while always "
                                                                 'appending new writes to the end.',
                                                                 'Even if you seek elsewhere for reading, '
                                                                 "writes in 'a+' mode still go to the end of "
                                                                 'the file, not to the sought position.'),
                                                                ('Why might a program store a tell() value '
                                                                 'to use later?',
                                                                 'To resume reading or writing from exactly '
                                                                 'where it left off in a later run or later '
                                                                 'step.',
                                                                 'A log-processing tool could remember a '
                                                                 'byte offset to avoid re-reading '
                                                                 'already-processed content.'),
                                                                ('Is it generally safe to seek to an '
                                                                 'arbitrary byte offset in a text-mode file?',
                                                                 'Not always; text mode offsets are safest '
                                                                 'when they come from a prior tell() call '
                                                                 'rather than an arbitrary guessed number.',
                                                                 'Encoding can make certain byte positions '
                                                                 'land in the middle of a multi-byte '
                                                                 'character, which text mode seeking does '
                                                                 'not always handle predictably for '
                                                                 'arbitrary offsets.'),
                                                                ('What happens if you write fewer or more '
                                                                 'characters than the original content at a '
                                                                 "seeked position using 'r+'?",
                                                                 'Writing fewer characters leaves leftover '
                                                                 'original characters after the new text; '
                                                                 'writing more can overwrite content beyond '
                                                                 'the intended field.',
                                                                 'Overwriting a fixed-width field safely '
                                                                 'requires writing exactly as many '
                                                                 'characters as the field originally '
                                                                 'occupied.'),
                                                                ('Does seek(0) always move to the very start '
                                                                 'of a file?',
                                                                 'Yes, seek(0) with the default whence '
                                                                 "argument moves to the file's first byte.",
                                                                 "seek's optional second argument can change "
                                                                 'the reference point, but by default it '
                                                                 'seeks relative to the start of the file.'),
                                                                ("What would happen if you used 'w+' instead "
                                                                 "of 'r+' to update part of an existing "
                                                                 'file?',
                                                                 'The file would be truncated immediately '
                                                                 'upon opening, destroying its existing '
                                                                 'content before any seek or write happened.',
                                                                 "This is why 'r+' is the correct choice "
                                                                 'when existing content must be preserved '
                                                                 'while only part of it is updated.'),
                                                                ('Can you both read and write using the same '
                                                                 "file handle opened with 'r+'?",
                                                                 "Yes, 'r+' supports both operations on the "
                                                                 'same handle.',
                                                                 'You can read some content, seek elsewhere, '
                                                                 'write new content, and continue reading or '
                                                                 'writing, all without reopening the file.'),
                                                                ('What does tell() report immediately after '
                                                                 "opening a file in 'r' mode, before any "
                                                                 'read?',
                                                                 '0, since the position starts at the very '
                                                                 'beginning of the file.',
                                                                 'The initial position is always 0 right '
                                                                 'after opening for reading, before any data '
                                                                 'has been consumed.'),
                                                                ('Why is overwriting a fixed-width field a '
                                                                 "practical use case for seek() plus 'r+'?",
                                                                 'It updates just one part of a file in '
                                                                 "place without rewriting the entire file's "
                                                                 'content.',
                                                                 'This avoids reading the whole file, '
                                                                 'modifying it in memory, and rewriting it '
                                                                 'all back, which is comparatively wasteful '
                                                                 'for a small, localized change.'),
                                                                ("What does appending always do with 'a+' "
                                                                 'mode, regardless of where you seek for '
                                                                 'reading?',
                                                                 'Writes always go to the current end of the '
                                                                 'file.',
                                                                 'This behavior protects append-only use '
                                                                 'cases, like logs, from accidentally '
                                                                 'overwriting earlier content even if the '
                                                                 'handle was seeked elsewhere for reading.'),
                                                                ('What is a risk of using tell() values '
                                                                 'across different program runs or different '
                                                                 'files?',
                                                                 'A tell() value is only meaningful for the '
                                                                 'exact same file content it was recorded '
                                                                 'against; using it against a changed or '
                                                                 'different file can seek to the wrong '
                                                                 'location.',
                                                                 "If the file's content changes between "
                                                                 'recording the offset and reusing it, the '
                                                                 'remembered position may no longer '
                                                                 'correspond to the intended logical '
                                                                 'location.'),
                                                                ('How would you read only a specific middle '
                                                                 'section of a large file?',
                                                                 "Seek to the section's starting byte "
                                                                 'offset, then read the number of bytes or '
                                                                 'characters needed.',
                                                                 'This avoids reading the entire file into '
                                                                 'memory just to reach one small section of '
                                                                 'interest.')],
                                                 'exercises': [('Report position after each read',
                                                                'Open a file containing a known string, read '
                                                                'it in two chunks of different sizes, and '
                                                                'print the file position after each read '
                                                                'using tell().',
                                                                ['Read the file in two separate read() calls '
                                                                 'with explicit sizes',
                                                                 'Call tell() after each read',
                                                                 'Print both reported positions'],
                                                                '3\n7',
                                                                'import tempfile\n'
                                                                'import os\n'
                                                                '\n'
                                                                'path = tempfile.mktemp()\n'
                                                                'with open(path, "w") as handle:\n'
                                                                '    handle.write("abcdefghij")\n'
                                                                '\n'
                                                                'with open(path, "r") as handle:\n'
                                                                '    handle.read(3)\n'
                                                                '    first_position = handle.tell()\n'
                                                                '    handle.read(4)\n'
                                                                '    second_position = handle.tell()\n'
                                                                '\n'
                                                                'print(first_position)\n'
                                                                'print(second_position)\n'
                                                                'os.remove(path)'),
                                                               ('Seek backward and re-read part of a file',
                                                                'Read an entire file, then seek back to the '
                                                                'beginning and read only the first six '
                                                                'characters again, printing both results.',
                                                                ['Read the whole file first',
                                                                 'Seek back to position 0',
                                                                 'Read and print exactly the first six '
                                                                 'characters'],
                                                                'Python Programming\nPython',
                                                                'import tempfile\n'
                                                                'import os\n'
                                                                '\n'
                                                                'path = tempfile.mktemp()\n'
                                                                'with open(path, "w") as handle:\n'
                                                                '    handle.write("Python Programming")\n'
                                                                '\n'
                                                                'with open(path, "r") as handle:\n'
                                                                '    everything = handle.read()\n'
                                                                '    handle.seek(0)\n'
                                                                '    beginning = handle.read(6)\n'
                                                                '\n'
                                                                'print(everything)\n'
                                                                'print(beginning)\n'
                                                                'os.remove(path)'),
                                                               ('Update a fixed-width field with r+',
                                                                'Create a file containing a fixed-width '
                                                                "status field, open it with 'r+', seek to "
                                                                "the field's start, overwrite it with a new "
                                                                'status of the same length, and print the '
                                                                'final file content.',
                                                                ['Write an initial fixed-width status value',
                                                                 "Open with mode 'r+' and seek to the status "
                                                                 "field's position",
                                                                 'Overwrite it with a new value of the same '
                                                                 'length and print the final content'],
                                                                'status:ACTIVE ',
                                                                'import tempfile\n'
                                                                'import os\n'
                                                                '\n'
                                                                'path = tempfile.mktemp()\n'
                                                                'with open(path, "w") as handle:\n'
                                                                '    handle.write("status:PENDING")\n'
                                                                '\n'
                                                                'with open(path, "r+") as handle:\n'
                                                                '    handle.seek(7)\n'
                                                                '    handle.write("ACTIVE ")\n'
                                                                '\n'
                                                                'with open(path, "r") as handle:\n'
                                                                '    print(handle.read())\n'
                                                                '\n'
                                                                'os.remove(path)')],
                                                 'mcqs': [('What does handle.tell() return?',
                                                           '',
                                                           'The current byte offset in the open file',
                                                           ['The total file size',
                                                            "The file's name",
                                                            'The number of lines read so far'],
                                                           'tell() reports where the next read or write will '
                                                           'begin, not the total size of the file.'),
                                                          ('What does handle.seek(5) do?',
                                                           '',
                                                           'Moves the current position to byte offset 5 from '
                                                           'the start',
                                                           ['Reads exactly 5 bytes',
                                                            'Deletes the first 5 bytes',
                                                            'Writes 5 blank bytes'],
                                                           'seek(offset) repositions the file handle to the '
                                                           'given byte offset before the next read or '
                                                           'write.'),
                                                          ("What is the key difference between 'r+' and 'w+' "
                                                           'modes?',
                                                           '',
                                                           "'w+' truncates the file first; 'r+' does not",
                                                           ["'r+' truncates the file first; 'w+' does not",
                                                            'They behave identically',
                                                            "'w+' only works on binary files"],
                                                           "'w+' behaves like 'w' and erases existing "
                                                           "content immediately, while 'r+' preserves it."),
                                                          ("In 'a+' mode, where do new writes go regardless "
                                                           'of seek position?',
                                                           '',
                                                           'Always to the current end of the file',
                                                           ['Wherever the handle last sought to',
                                                            'To the very beginning of the file',
                                                            "Nowhere; 'a+' does not support writing"],
                                                           'Append mode guarantees writes land at the end of '
                                                           'the file, even if reads were positioned '
                                                           'elsewhere.'),
                                                          ('What does seek(0) do by default?',
                                                           '',
                                                           'Moves the file position to the very first byte',
                                                           ['Closes the file',
                                                            'Moves to the last byte',
                                                            "Clears the file's contents"],
                                                           'With the default whence argument, seek(0) '
                                                           'repositions to the start of the file.'),
                                                          ('Why might you store a tell() value for later '
                                                           'use?',
                                                           '',
                                                           'To resume reading or writing from exactly the '
                                                           'same position later',
                                                           ["To calculate the file's total size",
                                                            'To automatically compress the file',
                                                            'To rename the file'],
                                                           'A remembered tell() offset lets a program resume '
                                                           'processing a file from where it previously '
                                                           'stopped.'),
                                                          ("What happens if you use 'w+' when you meant to "
                                                           "preserve an existing file's content?",
                                                           '',
                                                           'The file is truncated immediately, destroying '
                                                           'the existing content',
                                                           ['Nothing changes until you explicitly write',
                                                            'Python raises an error to prevent this',
                                                            'The content is backed up automatically first'],
                                                           "'w+' truncates on open just like plain 'w', "
                                                           'which is a common source of accidental data '
                                                           'loss.'),
                                                          ("Can 'r+' mode both read and write on the same "
                                                           'open file handle?',
                                                           '',
                                                           'Yes',
                                                           ['No, you must reopen the file to switch '
                                                            'operations',
                                                            'Only for binary files',
                                                            'Only if the file is empty'],
                                                           "'r+' supports both reading and writing through "
                                                           'the same handle without truncating existing '
                                                           'content.'),
                                                          ('Why is seeking to an arbitrary offset in a '
                                                           'text-mode file riskier than in binary mode?',
                                                           '',
                                                           'Encoding can make arbitrary offsets land in the '
                                                           'middle of a multi-byte character',
                                                           ['Text mode does not support seek() at all',
                                                            'Seeking always corrupts text files',
                                                            'Text files cannot be opened with seek enabled'],
                                                           'Byte offsets from a prior tell() call are the '
                                                           'safest to seek back to in text mode, due to '
                                                           'encoding considerations.'),
                                                          ("What is a practical benefit of seek() plus 'r+' "
                                                           'for updating one field in a file?',
                                                           '',
                                                           'It updates just that part in place without '
                                                           'rewriting the whole file',
                                                           ['It automatically validates the new value',
                                                            'It compresses the file afterward',
                                                            'It converts the file to binary mode'],
                                                           'Targeted in-place updates avoid the overhead of '
                                                           'reading, modifying, and rewriting an entire file '
                                                           'for a small change.')]},
            'temporary-files-and-directories': {'title': 'Working with Temporary Files and Directories',
                                                'introduction': 'Programs often need scratch space, files '
                                                                'that exist only for the duration of a task '
                                                                'and should not clutter the filesystem '
                                                                'afterward. This lesson uses the tempfile '
                                                                'module to create temporary files and '
                                                                'directories safely, including automatic '
                                                                'cleanup.',
                                                'definition': 'The tempfile module creates temporary files '
                                                              'and directories in a secure, '
                                                              'platform-appropriate location, optionally '
                                                              'cleaning them up automatically when no longer '
                                                              'needed.',
                                                'objectives': ['Create a temporary file using '
                                                               'tempfile.NamedTemporaryFile and write to it.',
                                                               'Create a temporary directory using '
                                                               'tempfile.TemporaryDirectory as a context '
                                                               'manager.',
                                                               'Explain why tempfile is safer than manually '
                                                               'choosing a hardcoded temporary path.',
                                                               'Clean up a temporary file or directory '
                                                               'explicitly when not using a context '
                                                               'manager.'],
                                                'syntax': 'tempfile.NamedTemporaryFile() creates a temporary '
                                                          'file object with a real filesystem name; '
                                                          'tempfile.TemporaryDirectory() creates a temporary '
                                                          'directory and, when used as a context manager '
                                                          '(with ... as path), automatically removes it and '
                                                          'its contents on exit.',
                                                'real_world': 'A program converting an uploaded file might '
                                                              'write its intermediate output to a temporary '
                                                              'file or directory, ensuring that scratch data '
                                                              'does not persist or conflict with other '
                                                              'concurrent runs.',
                                                'common_mistake': 'Hardcoding a fixed temporary path risks '
                                                                  'collisions between concurrent runs of the '
                                                                  'same program and may not work across '
                                                                  'different operating systems.',
                                                'best_practices': 'Use tempfile.TemporaryDirectory() as a '
                                                                  'context manager whenever possible so '
                                                                  'cleanup happens automatically, and use '
                                                                  'tempfile.mktemp()/NamedTemporaryFile() '
                                                                  'with explicit cleanup only when a context '
                                                                  'manager is not practical.',
                                                'note': 'TemporaryDirectory() automatically removes the '
                                                        'directory and everything inside it when the with '
                                                        'block exits, even if an exception occurred.',
                                                'summary': 'Use tempfile.NamedTemporaryFile or '
                                                           'tempfile.mktemp for temporary files and '
                                                           'tempfile.TemporaryDirectory for temporary '
                                                           'directories, preferring context managers so '
                                                           'cleanup is automatic and collision-free.',
                                                'examples': [('Create and use a temporary directory as a '
                                                              'context manager',
                                                              'import os\n'
                                                              'import tempfile\n'
                                                              '\n'
                                                              'with tempfile.TemporaryDirectory() as '
                                                              'directory:\n'
                                                              '    file_path = os.path.join(directory, '
                                                              '"scratch.txt")\n'
                                                              '    with open(file_path, "w") as handle:\n'
                                                              '        handle.write("temporary content")\n'
                                                              '    with open(file_path, "r") as handle:\n'
                                                              '        content = handle.read()\n'
                                                              '    exists_inside = '
                                                              'os.path.exists(directory)\n'
                                                              '\n'
                                                              'print(content)\n'
                                                              'print(exists_inside)\n'
                                                              'print(os.path.exists(directory))',
                                                              'temporary content\nTrue\nFalse',
                                                              'The directory exists while the with block '
                                                              'runs, but is automatically removed, along '
                                                              'with its contents, once the block exits.'),
                                                             ('Use NamedTemporaryFile directly',
                                                              'import tempfile\n'
                                                              'import os\n'
                                                              '\n'
                                                              'temp_file = '
                                                              'tempfile.NamedTemporaryFile(delete=False)\n'
                                                              'temp_file.write(b"named temp content")\n'
                                                              'temp_file.close()\n'
                                                              '\n'
                                                              'with open(temp_file.name, "rb") as handle:\n'
                                                              '    print(handle.read())\n'
                                                              '\n'
                                                              'os.remove(temp_file.name)',
                                                              "b'named temp content'",
                                                              'delete=False keeps the file available by its '
                                                              'real path after closing, so it can be '
                                                              'reopened and read before manual cleanup.'),
                                                             ('Why hardcoded temp paths risk collisions',
                                                              'import tempfile\n'
                                                              '\n'
                                                              'first_path = tempfile.mktemp()\n'
                                                              'second_path = tempfile.mktemp()\n'
                                                              '\n'
                                                              'print(first_path != second_path)',
                                                              'True',
                                                              'Each call to mktemp() generates a unique '
                                                              'path, unlike a hardcoded fixed name that '
                                                              'could collide between concurrent runs.')],
                                                'interviews': [('What does tempfile.TemporaryDirectory() '
                                                                'provide when used as a context manager?',
                                                                'A temporary directory that is automatically '
                                                                'removed, along with its contents, when the '
                                                                'with block exits.',
                                                                'This guarantees cleanup even if an '
                                                                'exception occurs while using the '
                                                                'directory.'),
                                                               ('What does tempfile.NamedTemporaryFile() '
                                                                'create?',
                                                                'A temporary file object that has a real '
                                                                'name on the filesystem, accessible via its '
                                                                '.name attribute.',
                                                                'Unlike some temporary file helpers, '
                                                                "NamedTemporaryFile's underlying file can be "
                                                                'reopened by its path while it still '
                                                                'exists.'),
                                                               ('Why might you pass delete=False to '
                                                                'NamedTemporaryFile()?',
                                                                'So the file is not automatically deleted '
                                                                'when it is closed, allowing it to be '
                                                                'reopened or used elsewhere first.',
                                                                'With delete=False, cleanup becomes the '
                                                                "caller's responsibility, typically via "
                                                                'os.remove() later.'),
                                                               ('What risk does hardcoding a fixed temporary '
                                                                'file path introduce?',
                                                                'Two concurrent runs of the same program '
                                                                'could collide by using the exact same path '
                                                                'simultaneously.',
                                                                'tempfile functions generate unique names '
                                                                'specifically to avoid this kind of '
                                                                'collision.'),
                                                               ('What does tempfile.mktemp() return?',
                                                                'A unique, unused temporary file path, '
                                                                'without actually creating the file.',
                                                                'Since the file does not yet exist, the '
                                                                'caller is responsible for creating and '
                                                                'later cleaning it up.'),
                                                               ('Why is using tempfile generally safer than '
                                                                'guessing a path manually?',
                                                                'It generates unique names in a '
                                                                'platform-appropriate, typically more secure '
                                                                'temporary location automatically.',
                                                                'Manual path guessing both risks collisions '
                                                                'and may not choose an appropriate or secure '
                                                                'location on every operating system.'),
                                                               ('What happens to files created inside a '
                                                                "TemporaryDirectory's with block once that "
                                                                'block exits?',
                                                                'They are deleted along with the directory '
                                                                'itself.',
                                                                'The entire directory tree, including any '
                                                                'files written inside it, is removed '
                                                                'automatically when the context manager '
                                                                'exits.'),
                                                               ('Does TemporaryDirectory clean up even if an '
                                                                'exception is raised inside the with block?',
                                                                'Yes, cleanup still happens because context '
                                                                'managers guarantee __exit__ runs regardless '
                                                                'of how the block ends.',
                                                                'This mirrors the general guarantee that a '
                                                                "with block's cleanup logic runs on both "
                                                                'normal exit and exception.'),
                                                               ('How would you confirm that two calls to '
                                                                'tempfile.mktemp() produced different paths?',
                                                                'Compare the two returned paths with !=; '
                                                                'they should not be equal.',
                                                                'Each call generates a fresh, unique name, '
                                                                'so two consecutive calls return different '
                                                                'paths.'),
                                                               ('What is a typical real-world use for a '
                                                                'temporary directory?',
                                                                'Holding intermediate scratch files for a '
                                                                'task, such as extracting an archive or '
                                                                'converting a file, without leaving leftover '
                                                                'clutter.',
                                                                'Once the task completes, the temporary '
                                                                'directory and everything in it can be '
                                                                'discarded automatically.'),
                                                               ('If you use tempfile.NamedTemporaryFile() '
                                                                'without delete=False, what happens when it '
                                                                'is closed?',
                                                                'By default, the file is deleted '
                                                                'automatically when it is closed.',
                                                                'This default behavior is convenient for '
                                                                'short-lived, purely in-process use of the '
                                                                'temporary file.'),
                                                               ("Is a temporary file's path guaranteed to be "
                                                                'the same across different runs of a '
                                                                'program?',
                                                                'No, it is generated uniquely each time, so '
                                                                'it generally differs between runs.',
                                                                'This uniqueness is intentional and is what '
                                                                'prevents collisions between separate '
                                                                'executions.'),
                                                               ('What module provides the TemporaryDirectory '
                                                                'and NamedTemporaryFile utilities?',
                                                                'The tempfile module, part of the standard '
                                                                'library.',
                                                                'tempfile ships with Python and needs no '
                                                                'separate installation.'),
                                                               ('Why might manual cleanup (os.remove) still '
                                                                'be necessary sometimes instead of relying '
                                                                'on a context manager?',
                                                                'When a temporary file must remain available '
                                                                '(for example, to be reopened by another '
                                                                'process) beyond the immediate with block.',
                                                                'delete=False combined with explicit, later '
                                                                "cleanup is the pattern used when the file's "
                                                                'lifetime needs to extend past a simple '
                                                                'context-managed block.'),
                                                               ('What is a benefit of letting the operating '
                                                                'system or tempfile choose the storage '
                                                                'location for temporary files?',
                                                                'It typically picks an appropriate, '
                                                                'writable, and sometimes more secure '
                                                                'directory automatically, without the '
                                                                'program needing to hardcode one.',
                                                                'This avoids assumptions about which '
                                                                'directories are writable or appropriate for '
                                                                'temporary storage on a given system.')],
                                                'exercises': [('Write and read inside a temporary directory',
                                                               'Create a temporary directory using '
                                                               'TemporaryDirectory, write two files into it, '
                                                               'and print the sorted list of file names '
                                                               'found inside before the directory is cleaned '
                                                               'up.',
                                                               ['Use tempfile.TemporaryDirectory as a '
                                                                'context manager',
                                                                'Write exactly two files inside it',
                                                                'Print the sorted list of file names while '
                                                                'still inside the with block'],
                                                               "['a.txt', 'b.txt']",
                                                               'import os\n'
                                                               'import tempfile\n'
                                                               '\n'
                                                               'with tempfile.TemporaryDirectory() as '
                                                               'directory:\n'
                                                               '    for name in ("b.txt", "a.txt"):\n'
                                                               '        with open(os.path.join(directory, '
                                                               'name), "w") as handle:\n'
                                                               '            handle.write("content")\n'
                                                               '    names = sorted(os.listdir(directory))\n'
                                                               '\n'
                                                               'print(names)'),
                                                              ('Confirm cleanup after the with block exits',
                                                               "Record a temporary directory's path inside a "
                                                               'TemporaryDirectory with block, then print '
                                                               'whether that path still exists after the '
                                                               'block has exited.',
                                                               ['Capture the directory path returned by the '
                                                                'context manager',
                                                                'Check and print its existence inside the '
                                                                'with block',
                                                                'Check and print its existence again after '
                                                                'the with block exits'],
                                                               'True\nFalse',
                                                               'import os\n'
                                                               'import tempfile\n'
                                                               '\n'
                                                               'with tempfile.TemporaryDirectory() as '
                                                               'directory:\n'
                                                               '    inside = os.path.exists(directory)\n'
                                                               '\n'
                                                               'after = os.path.exists(directory)\n'
                                                               'print(inside)\n'
                                                               'print(after)'),
                                                              ('Manually clean up a NamedTemporaryFile',
                                                               'Create a NamedTemporaryFile with '
                                                               'delete=False, write content to it, close it, '
                                                               'read the content back through its name, and '
                                                               'then remove it manually.',
                                                               ['Create the file with delete=False',
                                                                'Write and close it explicitly',
                                                                'Read the content back and then remove the '
                                                                'file manually'],
                                                               "b'manual cleanup example'\nFalse",
                                                               'import tempfile\n'
                                                               'import os\n'
                                                               '\n'
                                                               'temp_file = '
                                                               'tempfile.NamedTemporaryFile(delete=False)\n'
                                                               'temp_file.write(b"manual cleanup example")\n'
                                                               'temp_file.close()\n'
                                                               '\n'
                                                               'with open(temp_file.name, "rb") as handle:\n'
                                                               '    content = handle.read()\n'
                                                               '\n'
                                                               'print(content)\n'
                                                               'os.remove(temp_file.name)\n'
                                                               'print(os.path.exists(temp_file.name))')],
                                                'mcqs': [('What does tempfile.TemporaryDirectory() provide '
                                                          'as a context manager?',
                                                          '',
                                                          'A temporary directory automatically removed, with '
                                                          'its contents, on exit',
                                                          ['A directory that persists forever once created',
                                                           'A read-only directory',
                                                           'A directory that can only be used once per '
                                                           'program run'],
                                                          'TemporaryDirectory guarantees automatic cleanup '
                                                          'of the directory and its contents when the with '
                                                          'block exits.'),
                                                         ('What does passing delete=False to '
                                                          'NamedTemporaryFile() change?',
                                                          '',
                                                          'The file is not automatically deleted when '
                                                          'closed; cleanup becomes manual',
                                                          ['The file becomes permanent and cannot ever be '
                                                           'deleted',
                                                           'The file is created in binary mode only',
                                                           "The file's name is hidden from the caller"],
                                                          'delete=False shifts responsibility for removing '
                                                          'the file to the caller, typically via os.remove '
                                                          'later.'),
                                                         ('What risk does hardcoding a fixed temporary path '
                                                          'introduce?',
                                                          '',
                                                          'Collisions between concurrent runs of the same '
                                                          'program',
                                                          ['Automatic encryption failures',
                                                           'Slower file reads',
                                                           "Permanent loss of the operating system's temp "
                                                           'folder'],
                                                          'A fixed, shared path can be used by two '
                                                          'concurrent processes at the same time, causing '
                                                          'conflicts.'),
                                                         ('What does tempfile.mktemp() return?',
                                                          '',
                                                          'A unique, unused temporary file path, without '
                                                          'creating the file',
                                                          ['An already-open file handle',
                                                           'A list of all temporary files on the system',
                                                           "The operating system's temp directory path only"],
                                                          'mktemp() generates a unique path string; the '
                                                          'caller is responsible for creating the actual '
                                                          'file.'),
                                                         ('Does cleanup still happen for a '
                                                          'TemporaryDirectory if an exception is raised '
                                                          'inside its with block?',
                                                          '',
                                                          'Yes, cleanup still happens because context '
                                                          'managers guarantee __exit__ runs',
                                                          ['No, the directory is left behind permanently',
                                                           'Only if the exception is caught first',
                                                           'Only on Linux systems'],
                                                          'Context managers guarantee their exit/cleanup '
                                                          'logic runs regardless of whether the block '
                                                          'completed normally or raised.'),
                                                         ('Why is using the tempfile module generally '
                                                          'preferred over guessing a path manually?',
                                                          '',
                                                          'It generates unique, collision-resistant names in '
                                                          'an appropriate location automatically',
                                                          ['It is the only way to create any file in Python',
                                                           'It makes files permanently read-only',
                                                           'It automatically compresses every file created'],
                                                          'tempfile avoids the collision and '
                                                          'location-appropriateness risks of a manually '
                                                          'hardcoded path.'),
                                                         ('What happens to files written inside a '
                                                          "TemporaryDirectory's with block once it exits?",
                                                          '',
                                                          'They are deleted along with the directory itself',
                                                          ['They are automatically moved to the current '
                                                           'working directory',
                                                           'They remain, but the directory is deleted',
                                                           'They are converted to a zip archive'],
                                                          'The entire directory tree, including any files '
                                                          'inside it, is removed when the context manager '
                                                          'exits.'),
                                                         ('What module provides TemporaryDirectory and '
                                                          'NamedTemporaryFile?',
                                                          '',
                                                          'tempfile',
                                                          ['os', 'sys', 'shutil'],
                                                          "Both utilities are part of Python's standard "
                                                          'library tempfile module.'),
                                                         ('When might delete=False combined with manual '
                                                          'cleanup be appropriate for a temporary file?',
                                                          '',
                                                          'When the file needs to remain available beyond an '
                                                          'immediate context-managed block, such as being '
                                                          'reopened elsewhere',
                                                          ['Whenever the file is smaller than 1KB',
                                                           'Only when running on Windows',
                                                           'Never; delete=False is always discouraged'],
                                                          "delete=False is useful when a temporary file's "
                                                          'lifetime must extend past a simple with block, '
                                                          'with cleanup handled explicitly later.'),
                                                         ("Is a temporary file's generated path guaranteed "
                                                          'to repeat across different runs of a program?',
                                                          '',
                                                          'No, it is generated uniquely each time',
                                                          ['Yes, it is always identical across runs',
                                                           'Only if the same user runs the program',
                                                           'Only on the first run of the day'],
                                                          'Uniqueness per call is intentional, specifically '
                                                          'to avoid collisions between separate program '
                                                          'executions.')]}}}
