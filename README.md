# wslbin
A collection of small tools for WSL

## Tools for C programming Classes

* ProCcompile.sh : Compiles C source files in the specified directory using gcc-mingw.
* ProCexec.sh : Executes compiled binaries and logs results; use `--stdin=FILE` and optional `--stdin2=FILE` for one or two separate input sessions per binary.
* ProCjoinWord2pdf.py : Merge submitted docx files into single pdf file.
* ProCAIreport.py : Adds AI chat counts and log links to the grading Excel book.

* ProCtokenize.py : Converts C source code into a normalized token sequence for comparison, ignoring whitespace and comments while preserving literals.
* FindDuplicates.py : Groups matching C files from two `build/` directories, ignoring whitespace and comments.
* FindCopies.py : Groups C files with identical byte content from two `build/` directories.

* ProCcatsrc.sh : Concatenates C source files in a directory into a single PDF file.
* identity_check.sh : Detects C sourse files for identical content from a directory.
* Cstrip.py : Removes white spaces and line breaks from C source files. Used by identity_check.sh.

## For CoursePower

* mkCPupload : Organizes the names of PDF files in the current directory and generates a CSV file for grading.
* mkCPuploadDate : Extends mkCPupload by adding submission dates to the CSV file.
* mkCPhist : Reads a CSV file and generates a grade histogram as a PDF.

## Misc
* EEexpAddTopPagePDF.py : Add a ChkPage to PDFs submitted by students
* getRSSzip.sh : Get RSS ZIP file from the surf server
* mdunzip.sh : create a directory with the same name of the zip file and extract the contents into it.
