issue:
cmake .
make 
[  1%] [BISON][Bregex] Building parser with bison 2.3
...../foma/foma/regex.y:207.9-16: syntax error, unexpected identifier, expecting string
make[2]: *** [regex.c] Error 1
make[1]: *** [CMakeFiles/foma-static.dir/all] Error 2
make: *** [all] Error 2


cmake --trace . >> output_file.txt 2>&1

...
brew install bison (2.3 -> 3.8.2)
then manually looked for /usr/bin/bison and updated to /opt/homebrew/opt/bison/bin/bison in all CMake* files...
