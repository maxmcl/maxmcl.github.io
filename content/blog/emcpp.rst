Lessons from Effective Modern C++ 14
====================================
:date: 2021-11-08
:cover: {static}/static/1200.jpg
:summary: My personal notes from the book
:tags: C++, software development
:hide_summary: True

My personal notes from `Scott Meyer's awesome book <https://www.oreilly.com/library/view/effective-modern-c/9781491908419/>`__.

.. contents::

\

`Memory refresher`_
-------------------

- Stack: memory reclaimed automatically at the end of the scope
- Heap: memory has to be manually reclaimed: it can outlive the end of scope
- Pointer: pointer itself is stack-allocated, but pointed-to-content is heap allocated


`Item 21`_
----------

Using `make_shared/unique<T>` is preferred because in

.. code:: cpp

  some_func(std::unique_ptr<SomeType>(new SomeType), another_func());

the compiler is not required to generate code in the "left-to-right" order, i.e. it can do:

1. `new SomeType`
2. `another_func()`
3. `unique_ptr<SomeType>(...)`

in which case an exception in `another_func` could cause `SomeType*` to leak.

- Using `make_shared` allows the compiler to allocate a single memory chunk to \
  hold both the pointed-to object and the control block \
  (as opposed to 2 allocations if using ctor + new).
- Can't use brace initializer directly with the `make_` functions because `initializer_list` can't be *perfect forwarded*

`Item 22`_
----------

**Pimpl** idiom: pointer-to-implementation.

Replace data members of a class with a `unique_ptr` to an implementation class and
access those members through the pointer. Impl type must be forward-declared
in the class (*incomplete type*).

Reduces build times, because the details of the implementation are hidden from
the user, e.g. `#include` statements.

NOTE: To compile, the destructor and constructors should be
defined in the source file as well, otherwise the compiler will complain about
destroying an object with an incomplete type (from the `unique_ptr`'s dtor).

`Item 23`_
----------

Reminder: parameters are always lvalues

.. code:: cpp

  void f(SomeT t&&);
            // ^--- lvalue !

- `std::move` doesn't move
- `std::forward` doesn't forward
- at runtime, they do nothing at all
- they are merely **function templates** that perform casts:
    - `std::move` **always** casts to an rvalue
    - `std::forward` only casts to an rvalue **if** the argument was initialized
      with an rvalue

Sample implementation:

.. code:: cpp

  template<typename T>
  decltype(auto)
  move(T&& param) {
      using ReturnType = std::remove_reference_t<T>&&;
      return static_cast<ReturnType>(param);
  }

- `remove_reference_t<T>` is equivalent to `remove_reference<T>::type` and 
  removes any reference so that it becomes a "plain" type. 
  In other words, the return type will always be a rvalue
- `T&&` is a *universal reference*
- **rvalues** are candidates for moving: applying `std::move` to an object tells
  the compiler that it's elligible to be moved from

**WARNING**: can't move from a `const` object (because it usually would modify it)!
This will silently copy! Those sneaky bugs can be prevented:

.. code:: cpp

  struct C {
    ...
    C &operator=(const C &&c) = delete;
    C(const C &&c) = delete;
  }


`Item 24`_
----------

.. code:: cpp

  auto&& x = func();

  template<typename T>
  void some_func(T&&);

Those are both *universal references*: either lvalue **or** rvalue ref (also 
called *forwarding references* because they should always have `std::forward`
applied to them).

- Occurs when *type deduction* is used with rvalue ref
- They have the value of what they're initialized from (lvalue => lvalue,
  rvalue => rvalue). This initialization happens at the call site.
- Type deduction **MUST OCCUR**:
  - constness will prevent it: `const T&&` is not a universal ref
  - having a templated method doesn't guarantee it, e.g.:

.. code:: cpp

  template<typename T>
  class V {
    void push_back(T&&);
    template<typename ...Args>;
    void emplace_back(Args... args);
  }

    `push_back`'s signature depends on `V` being instantiated, so its parameters'
    type will be known, e.g.

.. code:: cpp

  V<int>().push_back(1);

    `push_back`'s signature would be `int&&` => no type deduction. However,
    `emplace_back` has a universal reference, because the param type is not bound
    to the object

This is just an abstraction of how it works, in reality it relies on
`reference collapsing`.

`Item 25`_
----------

- Never move universal references: they might be lvalues, which would incur a copy
- when returning a rvalue param, use move: otherwise, a copy would occur
- **DON'T MOVE LOCAL OBJECTS:** this is already done by the *return value optimization*
  (RVO), also dubbed *copy elision*. **Function parameters do not apply**

`Item 26`_
----------

- Combining universal references with function overloading is almost always a
  bad idea. They instantiate to create exact matches for almost any arguments,
  i.e. they might be preferred to the overloads.
  Another ex, a perfect forwarding ctor taking a universal ref might be called
  before compiler generated ctors (leading to compilation errors)
- when a template instantiation and a non-template function are equally good
  matches, the non-template is always preferred (cpp rule)
- member function templates **never suppress** generation of special member
  functions (ctors, dtors, assignment ops) [ref item 17](TODO)


`Item 27`_
----------

**Problem:** how to make a universal reference function parameter not be an exact match for
any signature:

.. code:: cpp

  #include <iostream>

  void f(int) { std::cout << "int" << std::endl; };

  template <typename T> void f(T &&) { std::cout << "T&&" << std::endl; }

  int main() {
    f(1l); // outputs "T&&" -- expected long to be converted to int, but no
  }

1. Make separate `impl` functions that provide extra parameters (tags) that are
   not universal references (**tag dispatch**).

.. code:: cpp

  #include <iostream>

  void f_impl(int, std::true_type) { std::cout << "int" << std::endl; };

  template <typename T> void f_impl(T &&, std::false_type) {
    std::cout << "T&&" << std::endl;
  }

  template <typename T> void f(T &&t) {
    std::cout << "f delegates to ";
    f_impl(t, std::is_integral<std::remove_reference_t<T>>());
  }

  int main() {
    f(1l); // outputs "f delegates to int"
    f(1.0); // outputs "f delegates to T&&"
  }
       
2. In other cases, `std::enable_if` can be used to `disable` template instances,
i.e. the compiler would behave like they are not there.

.. code:: cpp

  #include <iostream>

  void f(int) { std::cout << "int" << std::endl; };

  template <typename T, typename = typename std::enable_if_t<
                            !std::is_integral<std::remove_reference_t<T>>::value>>
  void f(T &&) {
    std::cout << "T&&" << std::endl;
  }

  int main() {
    f(1l);    // outputs "int"
    f(1.0);   // outputs "T&&"
    f("abc"); // outputs "T&&"
    size_t x{0};
    f(x); // outputs "int" -- make sure this isnt interpreted as size_t&
  }

3. Fortunately this is made easier by C++ 20 `concepts`:

To compile with clang 13 -- make sure `libc++-13` is installed as well:
.. code:: bash
    
  clang++-13 -std=c++20 -stdlib=libc++ file.cpp

.. code:: cpp

  #include <concepts>
  #include <iostream>

  void f(std::integral auto) { std::cout << "int" << std::endl; };

  void f(auto) { std::cout << "T&&" << std::endl; }

  int main() {
    f(1l);    // outputs "int"
    f(1.0);   // outputs "T&&"
    f("abc"); // outputs "T&&"
    size_t x{0};
    f(x); // outputs "int"
  }

or the slightly more verbose and confusing

.. code:: cpp

  #include <concepts>
  #include <iostream>

  void f(int) { std::cout << "int" << std::endl; };

  template <typename T>
  requires (!std::integral<std::remove_reference_t<T>>) void f(T &&) {
    std::cout << "T&&" << std::endl;
  }

  int main() {
    f(1l);    // outputs "int"
    f(1.0);   // outputs "T&&"
    f("abc"); // outputs "T&&"
    size_t x{0};
    f(x); // outputs "int"
  }

`Item 28`_
----------

C++ forbids **references to references**. Under certain conditions, the compiler
might produce some and will resolve them with **reference collapsing**:

  - if either reference is an lvalue, the result is an lvalue. Otherwise (both
    rvalues), the result is an rvalue.

.. code:: cpp

  template<typename T>
  void f(T&& t);

  int x{0};
  f(x); // (int)&& -> int&
  f(&x); // (int&)&& -> int&
  f(1); // (int&&)&& -> int&&

`Item 29`_
----------

If you don't know the types used, assume that move semantics are **not**
cheap, present and used (e.g. when designing generic libraries).

- Types that are stack allocated will require a full copy to move, whereas most
  containers normally just require to copy a pointer because they are heap allocated
  (`std::array` vs `std::string` or `std::vector` for example)

- If `std::move` is not `noexcept` the compiler has to rely on a copy

`Item 30`_
----------

Perfect forwarding recap: forward types with their characteristics: lvalue, rvalue,
const, volatile. The result of the "perfect forwarding function" must match the
result of the function it forwards to.

Perfect forwarding edge cases:

- compiler can't deduce types, e.g.

   - brace initializer passed to function template
   - passed overloaded or templated function (fix: specify which function to use)

- compiler could deduce wrong type


`Item 31`_
----------

Avoid default `lambda` captures modes:

- if a parameter capture by reference has a shorter lifetime than the lambda,
  the reference in the lambda can dangle. Using named reference captures makes
  it more obvious that references can dangle
- pointers captured by value would be copied, but nothing prevents external code
  from dropping that pointer, causing copies to dangle
- **captures apply only to non-static local variables** (in the scope where the
  lambda is created): problems with lambdas in member functions because of
  the `this` pointer. Capturing (everything) by value would implictly copy `this`
- static objects can't be captured but can be accessed inside lambdas, this can
  give the false impression of lambdas being insulated from changes in those statics

`Item 32`_
----------

C++ 14 has a new capture mechanism: `init captures`. It can do everything the
other capture modes do and more (namely `move captures`). You can define the name
of the capture and initialize it to some expression, e.g.

.. code:: cpp

  auto it = [something = std::make_unique<SomeClass>(some_arg)](){
    // do stuff
  }

`Item 33`_
----------

To perfect forward `auto` type arguments (e.g. in a `auto`'d lambda), use

.. code:: cpp

  auto mylamb = [](auto&&... params) { // 1

    return do_work(std::forward<decltype(params)>(params)...);  // 2
  };

1. universal ref'd `auto` type to allow perfect forwarding later
2. `decltype(params)` to get an lvalue if `params` is lvalue and rvalue if rvalue
    (forward works a expected even though generally a non-ref type is specified
    instead of rvalue)

`Item 34`_
----------

Prefer lambdas over `std::bind`:

- Binds evaluate their arguments at "bind time" (the arguments become objects within the scope of the bind).
- Binds work through function pointers whereas lambdas use regular function calls, which means code is more likely to be inlined by the compiler.
- When functions are overloaded, binds would fail to compile since the compiler wouldn't know which function to use. It must be manually specified whereas it can be deduced by the usage for lambdas.
- The way arguments passed to a bind are stored (value or ref) is also less clear.

`Item 35, 36, 37 and 38`_
-------------------------
C++11 introduced concurrency into the language and stdlib.

Prefer task-based over thread-based: use `std::async` instead of managing `std::thread`

`std::async` returns a `future`, which will contain the result of the concurrent task.
It also contains the exception (access both through `get`)

3 meanings of `thread` in concurrent C++:

1. *Hardware threads*: what performs the computation on the CPU
2. *Software threads*: threads managed by the OS
3. *`std::thread`s*: C++ objects that are handles on software (OS) threads

Using async lets the thread management be done by the stdlib.

Mixes poorly with `thread_local` because no guarantee where the task will run
(depends on the policy used with `async` and where `wait/get` are called.

Declare threads last in a class: they may start running right after initialization,
so we must make sure all data members are initialized before they run in case
they need to access the state.

`Item 39`_
----------

`std::promise<void>` can be used as a one-shot channel:

.. code:: cpp

  #include <future>
  #include <iostream>
  #include <thread>

  int main() {
    std::promise<void> barrier;
    auto future = barrier.get_future();
    std::thread t([barrier = std::move(barrier)]() mutable {
      using namespace std::chrono_literals;
      std::this_thread::sleep_for(1s);
      std::cout << "Setting barrier\n";
      barrier.set_value();
    });
    std::cout << "Waiting for thread\n";
    future.wait();
    std::cout << "Done" << std::endl;
    t.join();
  }

Outputs:

::

  Waiting for thread
  Setting barrier
  Done

as soon as the barrier is set, the program terminates. `std::promise` provides a layer of abstraction on top of `condvar` and `mutex`. Using a `shared_future` instead, we can easily implement a `notify all` kind of logic:

.. code:: cpp

  #include <future>
  #include <iostream>
  #include <thread>

  int main() {
    std::promise<void> barrier;
    auto future = barrier.get_future().share();
    std::thread t([barrier = std::move(barrier)]() mutable {
      using namespace std::chrono_literals;
      std::this_thread::sleep_for(1s);
      std::cout << "Setting barrier\n";
      barrier.set_value();
    });
    std::thread also_waits([&future]() {
      std::cout << "Waiting for thread\n";
      future.wait();
      std::cout << "Done\n";
    });
    std::cout << "Waiting for thread\n";
    future.wait();
    std::cout << "Done\n";
    also_waits.join();
    t.join();
    std::cout << std::endl;
  }

which outputs:

::
  
  Waiting for thread
  Waiting for thread
  Setting barrier
  Done
  Done


`Item 40`_
----------

`std::atomic<T>` act like `T` is protected by a `mutex`, only tey rely on 
special hardware instructions that are more efficient.

Atomic operations are perceived as though they happen at once by other threads,
even if they are read-modify-write operations.

Simultaneous readers and writers of a value => `data race`.

Usage of `atomics` prevents the compiler from reordering statements such that
the sequence of operations on `atomic` variables must be maintained (in
`sequential consistency` mode).

`Volatile memory`: special memory that can be read from/written to by external
things, the compiler must not optimize away read or writes to that memory (e.g.
shared memory for IPC or memory mapped I/O).

`Copy` and `move` constructors and assignment operators aren't defined on atomics,
must use the `load` and `store` functions.

`Item 41`_
----------
Use `pass by value` for parameters that are cheap to be moved or copied.

.. code:: cpp

   void f(std::string&& x);

   void g(std::string x);

   template<typename T>
   void h(T&& x);

in the case of `f`, it can only receive an `rvalue`. In the case of `g`, a copy
must be made no matter what is provided. If an `rvalue` is provided, the `move`
constructor would be invoked.

This can result in extra calls that can be avoided, e.g by using `f` or `h` --
the universal reference way. However the cost of calling a `move` constructor
or assignment operator might be minimal, so `f` can be a good option (e.g. when.
it's a pointer). For other cases, `move` construction/assignment can be as
expensive as a copy operation (e.g. an `std::array`).

`Pass by value` suffers of the `slicing problem`, e.g.

.. code:: cpp

   struct A {};
   struct B : A {};
   void f(A);

if an instance of `B` was passed to `f`, it would see an `A` object, thus "slicing"
the properties and methods defined in `B`.

`Item 42`_
----------

Use `emplace` when inserting objects when possible: this can avoid the creation
and destruction of a temporary object.
