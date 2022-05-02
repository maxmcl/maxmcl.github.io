gdb adventure: Grokking `std::string`'s memory layout
=====================================================
:date: 2022-05-01
:cover: {static}/static/string.png
:summary: A `std::string` case study with `gdb`
:tags: C++, low level, gdb
:hide_summary: True

Playing with `gdb` and grokking C++ `std::string`'s memory layout. All experiments
are compiled with `gcc 9.4.0`, which is the default version on Ubuntu 20.04.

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
one of our objects in `gdb` . For this, I will also remove the sanitizers and 
put the lowest level of compiler optimizations.

.. code:: bash

  g++ -g -O0 string.cpp

We can break on line 49 (before the `move` call) such that `s` and `ss` contain
values and print them both:

.. code:: gdb

  (gdb) p s
  $1 = {length = 5, buffer = 0x55555556aeb0 "abcde"}
  (gdb) p ss
  $2 = {length = 10, buffer = 0x55555556aed0 "Very long "}

`gdb` is actually pretty helpful here and prints all the member properties, as
well as which character sequence their `buffer` s are pointing to.

Lets take it a step further and print their addresses in the memory:

.. code:: gdb

   (gdb) p &s
   $3 = (String *) 0x7fffffffdc80
   (gdb) p &ss
   $4 = (String *) 0x7fffffffdc90

right away we can recognize the large gap in the address space between the `buffer`
pointer values and the `String` objects. As it turns out, that is because the
pointer point to `heap` addresses, whereas the objects are allocated on the `stack`:

.. code:: gdb

  (gdb) info proc mappings
  process 187087
  Mapped address spaces:

            Start Addr           End Addr       Size     Offset objfile
        ...
        0x555555559000     0x55555557a000    0x21000        0x0 [heap]
        ...
        0x7ffffffde000     0x7ffffffff000    0x21000        0x0 [stack]
        ...
    0xffffffffff600000 0xffffffffff601000     0x1000        0x0 [vsyscall]

 (a lot of lines omitted). To wrap up our inspection, lets examinate the stack
 on the 2 addresses of the `String` objects, recalling they are both 16 bytes
 long:
 
 .. code:: gdb

  (gdb) x/16bx 0x7fffffffdc80
  0x7fffffffdc80:	0x05	0x00	0x00	0x00	0x00	0x00	0x00	0x00
  0x7fffffffdc88:	0xb0	0xae	0x56	0x55	0x55	0x55	0x00	0x00

  (gdb) x/16bx 0x7fffffffdc90
  0x7fffffffdc90:	0x0a	0x00	0x00	0x00	0x00	0x00	0x00	0x00
  0x7fffffffdc98:	0xd0	0xae	0x56	0x55	0x55	0x55	0x00	0x00

we can quickly spot that the first line contains the length (`0x0a` is 10) and
the second the heap address we've seen before. Using `2gx` makes it easier to see:

.. code:: gdb

  (gdb) x/2gx 0x7fffffffdc80
  0x7fffffffdc80:	0x0000000000000005	0x000055555556aeb0

  (gdb) x/2gx 0x7fffffffdc90
  0x7fffffffdc90:	0x000000000000000a	0x000055555556aed0

`g` prints 16 bytes at once instead of a single one for `b`. Finally, we can
make sure our content is properly stored on the heap by reading the `length` from
the respective buffer addresses... or letting `gdb` treat them as `C-string` s 
since they all null-terminated anyways:

.. code:: gdb

  (gdb) x/s 0x000055555556aeb0
  0x55555556aeb0:	"abcde"

  (gdb) x/s 0x000055555556aed0
  0x55555556aed0:	"Very long "

Everything is as expected, lets now see if this can translate to `std::string`

`Examining `std::string``_
--------------------------

We can now safely trash away all the previous code, we won't need it. We could
obviously just look at the C++ standard lib source code, but where's the fun in 
that? Maybe we'll save it for the end.

Lets begin by making a simple program that prints the size of various strings:

.. code:: cpp

  #include <iostream>
  #include <string>

  int main() {
    auto x = std::string{"ABCD"};
    auto y = std::string(48, 'A');
    std::cout << sizeof(x) << " " << sizeof(std::string{}) << " " << sizeof(y)
              << std::endl;
  }

We can again compile it in debug mode and without optimizations to get the
following output:

::

  32 32 32

Uh. So all 3 strings were allocated `more` memory than our implementation, but
their size also didn't vary with the length of the character sequence.

Lets move to `gdb` and inspect `x` and `y` like we did before:

.. code:: gdb

  (gdb) p x
  $1 = "ABCD"

  (gdb) p y
  $2 = 'A' <repeats 48 times>

  (gdb) p &x
  $3 = (std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > *) 0x7fffffffdc80

  (gdb) p &y
  $4 = (std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> > *) 0x7fffffffdca0

Now instead of seeing the helpful output we had, we can only see the string's value.
I presume this has to do with the `libstdc++` our program is linking against
not being a debug build.

.. code:: bash

  ldd a.out 
      linux-vdso.so.1 (0x00007ffdb09e2000)
      libstdc++.so.6 => /lib/x86_64-linux-gnu/libstdc++.so.6 (0x00007fa8d06b5000)
      libgcc_s.so.1 => /lib/x86_64-linux-gnu/libgcc_s.so.1 (0x00007fa8d069a000)
      libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6 (0x00007fa8d04a8000)
      libm.so.6 => /lib/x86_64-linux-gnu/libm.so.6 (0x00007fa8d0359000)
      /lib64/ld-linux-x86-64.so.2 (0x00007fa8d08b2000)

  file /lib/x86_64-linux-gnu/libstdc++.so.6
  /lib/x86_64-linux-gnu/libstdc++.so.6: symbolic link to libstdc++.so.6.0.28

  file /lib/x86_64-linux-gnu/libstdc++.so.6.0.28 
  /lib/x86_64-linux-gnu/libstdc++.so.6.0.28: ELF 64-bit LSB shared object, x86-64, version 1 (GNU/Linux), dynamically linked, BuildID[sha1]=c90e6603c7cdf84713cd445700a575d3ea446d9b, stripped

after following the symbolic link to the actual shared lib we can see that it is
in fact stripped. Oh well. So back to our addresses, we can examine the stack
as we did before, this time reading 32 bytes or `4g` s:

.. code:: gdb

  (gdb) x/32bx 0x7fffffffdc80
  0x7fffffffdc80:	0x90	0xdc	0xff	0xff	0xff	0x7f	0x00	0x00
  0x7fffffffdc88:	0x04	0x00	0x00	0x00	0x00	0x00	0x00	0x00
  0x7fffffffdc90:	0x41	0x42	0x43	0x44	0x00	0x7f	0x00	0x00
  0x7fffffffdc98:	0x82	0x54	0x55	0x55	0x55	0x55	0x00	0x00

  (gdb) x/32bx 0x7fffffffdca0
  0x7fffffffdca0:	0xb0	0xae	0x56	0x55	0x55	0x55	0x00	0x00
  0x7fffffffdca8:	0x30	0x00	0x00	0x00	0x00	0x00	0x00	0x00
  0x7fffffffdcb0:	0x30	0x00	0x00	0x00	0x00	0x00	0x00	0x00
  0x7fffffffdcb8:	0x90	0x54	0x55	0x55	0x55	0x55	0x00	0x00

Something interesting happens. At offset `0x7fffffffdc90`, we can see something
familiar: `0x41 0x42 0x43 0x44`, which is one of our input sequences, `ABCD`.

Printing `&x` as `4gx`

.. code:: gdb

  (gdb) x/4gx 0x7fffffffdc80
  0x7fffffffdc80:	0x00007fffffffdc90	0x0000000000000004
  0x7fffffffdc90:	0x00007f0044434241	0x0000555555555482

we can spot another interesting thing. The first 8 bytes contain the address
where we spotted `ABCD`, which is allocated in the 32 bytes reserved for the string
and the second appears to contain the length.

So the `stdlib`'s implementation is quite similar to ours as it turns out, but
they appear to have some kind of extra stack-allocated buffer where they store
the data. Odd. The rest looks like nothing recognizable, so it's probably unused
memory.

Lets now go back to `&y` and do the same thing:

.. code:: gdb

  (gdb) x/4gx 0x7fffffffdca0
  0x7fffffffdca0:	0x000055555556aeb0	0x0000000000000030
  0x7fffffffdcb0:	0x0000000000000030	0x0000555555555490

this time, we can spot right away that the address is heap allocated, and 48
`A` s are nowhere to be found in the stack-allocated buffer. We can also see
that the length of 48 `0x30` was written in the stack allocated buffer as well
as in the second 8 bytes chunk. Not sure why!

For everything to make sense, we should be able to retrieve our character
sequences by reading from the internal pointers addresses like we did for our
implementation:

.. code:: gdb

  (gdb) x/s 0x00007fffffffdc90
  0x7fffffffdc90:	"ABCD"

  (gdb) x/s 0x000055555556aeb0
  0x55555556aeb0:	'A' <repeats 48 times>

in the case of `&x`, it simply confirms what we were able to observe directly
and, in the case of `&y`, it confirms what we assumed.

It turns out this discrepancy is because of `SSO`, or `small strings optimization`
(and not `single sign on`). [IBM](https://www.ibm.com/support/pages/small-string-optimized-sso-string-class) have a small (although not directly related)
explanation for a more generic memory optimization technique called `small buffer
optimization`, which is essentially the same but for generic buffers:

::

  The Small Buffer Optimization (SBO) is a well-known optimization technique that can reduce the number of dynamic memory allocations that occur at program execution time. Stack memory allocations are faster than heap memory allocations. The idea behind SBO is that if an object that would normally be created on the heap is small enough to fit inside of a small buffer allocated for the object, the application will use the buffer for storage instead of requesting memory to be allocated dynamically from the heap. This reduces the runtime overhead typically associated with dynamic memory allocation and can thereby improve runtime performance.

In a nutshell, allocating on the stack is much faster and most applications tend
to frequently allocate small objects. This makes the overhead even larger so it's
preferable to reserve stack memory to allocate them there.
