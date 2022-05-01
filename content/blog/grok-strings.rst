gdb adventure: Grokking `std::string`'s memory layout
=====================================================
:date: 2022-05-01
:cover: {static}/static/string.png
:summary: A `std::string` case study with `gdb`
:tags: C++, low level, gdb
:hide_summary: True

Playing with `gdb` and grokking C++ `std::string`'s memory layout

.. contents::

\

`A detour on strings`_
----------------------

What is a string? Conceptually, strings are nothing more than a sequence of
`uint8` values. The C-string implementation famously `null-terminates` them, i.e.
a null byte `\0` is appended at the end of the array (sequence) to indicate the
end of the string. This makes it so it's unnecessary to pass the length of the array
around, but can lead to overflow issues if manipulated.

However we can simply think of them as `std::array<char>` or `std::vector<char>`
depending if they are `stack` or `heap` allocated. Lets assume they will be heap
allocated. It seems logical to assume `string` s would behave like `vector` s,
that is they would allocate a contiguous chunk of memory on the heap and 
maintain a pointer to it and its length.

This represents our mental model so far

.. code:: cpp

  struct String {
    size_t length;
    char *buffer;
  }

and this could be a potential very simplified and not production ready implementation:

.. code:: cpp

  #include <cstring>
  #include <iostream>

  struct String {
    size_t length;
    char *buffer;

    String(size_t _length, const char *value = nullptr)
        : length(_length), buffer(new char[length]) {
      if (value) {
        // The user is responsible to make sure value's size is <= length
        std::memcpy(buffer, value, length);
      }
    };
    ~String() { delete[] buffer; };
    String(const String &other) : length(other.length), buffer(new char[length]) {
      *buffer = *other.buffer;
    };
    String operator=(const String &other) {
      length = other.length;
      *buffer = *other.buffer;
      return *this;
    }
    // We take ownership of other, but we had nothing to free yet
    String(String &&other) : length(other.length), buffer(nullptr) {
      std::swap(buffer, other.buffer);
    }
    // We take ownership of other, but we want it to free our memory
    String operator=(String &&other) {
      length = other.length;
      std::swap(buffer, other.buffer);
      return *this;
    }

    friend std::ostream &operator<<(std::ostream &o, const String &value) {
      o << "String: ";
      o.write(value.buffer, value.length);
      return o;
    }

    void emplace(const char *value) { std::memcpy(buffer, value, length); }
  };

Designing a remotely good string implementation was not the point of this experiment,
so lets just confirm this works by adding a simple program that tests all the
functionalities:

.. code:: cpp

  int main() {
    String s(5, "abcde"); // length == 5
    String ss(10);
    ss.emplace("Very long sentence"); // length >= 10
    String sss = std::move(ss);
    std::cout << s << '\n';
    s = std::move(sss);
    std::cout << s << std::endl;
  }

We can compile it with sanitizers on to make sure we are not doing anything wrong
with our memory allocations and manipulations:

.. code:: bash

  g++ -fsanitize=address,undefined string.cpp 

This outputs

::

  String: abcde
  String: Very long 

which is what we expected.

Finally, lets print the size in bytes that one of our strings occupies in memory.
We can change the last line of our `main` to:

.. code:: cpp

  std::cout << s << '\n' << sizeof(s) << std::endl;

and we get the new output:

::

  16

which makes sense since both a pointer and `size_t` occupy 8 bytes each.


`First inspection in gdb`_
--------------------------

Let's recompile our program with debug symbols and look at the memory layout of
one of our objects in `gdb`. For this, I will also remove the sanitizers and 
put the lowest level of compiler optimizations.

.. code:: bash

  g++ -g -O0 string.cpp


