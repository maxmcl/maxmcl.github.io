The runtime concept idiom in C++
==================================
:date: 2022-06-02
:cover: {static}/static/5462.jpg
:summary: Exploring the runtime concept idiom
:tags: C++, software development
:hide_summary: True

Notes on the runtime concept idiom, aka `type erasure <https://en.wikibooks.org/wiki/More_C%2B%2B_Idioms/Type_Erasure>`__

.. contents::

\

`Polymorphism and runtime concepts`_
------------------------------------
I stumbled upon this while watching
`one of Sean Parent's amazing talks <https://www.youtube.com/watch?v=QGcVXgEVMJg>`__
and later realized there were lots of 
`writeups <https://gracicot.github.io/conceptmodel/2017/09/13/concept-model-part1.html>`__,
discussions and even `libraries <https://github.com/ldionne/dyno>`__ on the subject.

Essentially, **the goal is to provide a generic interface over heterogenous types**.
The most common and popular way to achieve this in C++ is to provide an `interface`
and use `inheritance` to customize the behavior.

Lets use a contrived example and evolve it through various design changes to illustrate how one could come up with the ideas behind runtime concepts.

`Example: message passing`_
---------------------------
Lets assume we want to build a feature to provide messages to a consumer that it can interact it. For this specific example, we'll assume the consumer only needs to print the contents of the message to standard out.

One possible implementation would be like this

.. code:: cpp

  #include <iostream>

  struct Message {
    std::string value;
    void print() const { std::cout << "Message: " << value << std::endl; }
  };

  struct Consumer {
    void process(Message message) const { message.print(); }
  };

  int main() { Consumer().process({"hi"}); }

If we compile it and run it we get

::

  Message: hi

Now the next thing one might want to provide is the ability for the consumer to handle various mesage types.

There are two natural solutions to this problem in C++: the first is `polymorphism` through inheritance and the second is `templating`, or `dynamic` and `static` dispatch.

`Multiple types: polymorphism approach`_
----------------------------------------

We can define our (virtual) base class like this, exposing a `print` function:

.. code:: cpp

  struct Printable {
    virtual ~Printable() = default;
    virtual void print() const = 0;
  };

and provide derived implementations like so:

.. code:: cpp

  struct Message : public Printable {
    std::string value;
    explicit Message(std::string &&_value) : value(std::move(_value)){};
    virtual void print() override const { std::cout << "Message: " << value << std::endl; }
  };

  struct Dummy : public Printable {
    virtual void print() override const { std::cout << "Dummy" << std::endl; }
  };

Note however that this forces us to change our Consumer API:

.. code:: cpp

  struct Consumer {
    void process(Printable &message) const { message.print(); }
  };

We now must take a `Printable&` instead of a value! This is because our `Printable` type can't be instatiated since it's an interface. This makes the main a bit more clunky but it still works:

.. code:: cpp

  int main() {
    Consumer consumer;
    Message msg{"hi"};
    consumer.process(msg);
    Dummy dummy{};
    consumer.process(dummy);
  }

::
  
  Message: hi
  Dummy

Cool. I mentioned templates were another approach, lets see what that would look like.

`Aside 1`_
-----------

Why is `virtual` needed at all? What would happen if we would just make a subclass and pass-by-value? Lets update our code:

.. code:: cpp

  struct Printable {
    void print() { std::cout << "Printable" << std::endl; };
  };

  struct Message : public Printable {
    std::string value;
    explicit Message(std::string &&_value) : value(std::move(_value)){};
    void print() const { std::cout << "Message: " << value << std::endl; }
  };

  struct Dummy : public Printable {
    void print() const { std::cout << "Dummy" << std::endl; }
  };

  struct Consumer {
    void process(Printable message) const { message.print(); }
  };

  // ...


The output:

::

  Printable
  Printable

It doesn't work, but it makes sense, right? The compiler construct a `Printable` from any of the derived classes, and thus the type seen is `Printable` and then `Printable::print` is invoked. This is known as `object slicing`:

.. code:: cpp

  #include <iostream>

  struct A {
    int a{12};
    friend std::ostream &operator<<(std::ostream &o, const A &self) {
      return o << "A [a: " << self.a << "]";
    }
  };

  struct B : public A {
    int b{13};
    friend std::ostream &operator<<(std::ostream &o, const B &self) {
      return o << "B [a: " << self.a << ", b: " << self.b << "]";
    }
  };

  int main() {
    B b;
    A &a = b;
    std::cout << "sizeof(a) = " << sizeof(a) << ", sizeof(b) = " << sizeof(b)
              << '\n';
    std::cout << b << '\n' << a << '\n';
  }

::

  sizeof(a) = 4, sizeof(b) = 8
  B [a: 12, b: 13]
  A [a: 12]

The information from `b` is just gone. So what is it about that combination of `virtual` and passing a `pointer/reference` (indirection) that causes our first iteration to work?

`Aside 2`_
-----------

First, can we take the previous example a bit further? Changing the `main`'s last line to:

.. code:: cpp

  std::cout << b << '\n' << static_cast<B &>(a) << '\n';

We can now observe:

::

  sizeof(a) = 4, sizeof(b) = 8
  B [a: 12, b: 13]
  B [a: 12, b: 13]

Taking it even further:

.. code:: cpp

   // ...as before

  struct C : public A {
    int c{14};
    friend std::ostream &operator<<(std::ostream &o, const C &self) {
      return o << "C [a: " << self.a << ", c: " << self.c << "]";
    }
  };

  template <typename T> void witchcraft(A &a) {
    std::cout << static_cast<T &>(a) << '\n';
  }

  int main() {
    B b;
    witchcraft<B>(b);
    C c;
    witchcraft<C>(c);
  }

::

  B [a: 12, b: 13]
  C [a: 12, c: 14]

We've just unlocked most of the puzzle: through the use of `indirection`, we were able to store various types in their base class, allowing "polymorphic" behavior of the object `a` through proper casting. This is also fine from the point of view of the compiler because, as far as it knows, there aren't multiple types, there is only a (sized) pointer to the base class. Note that this `A &a = B{}` only works because a base class can always be constructed from a derived class.

In other words, when we just take a reference/pointer, the information we really want to access is still there, it's just hidden from us. The problem though is that we had to make careful use of casts in a situation where we *knew* which type was *really* stored in `a`. What we really want is for this to happen, no matter the derived class stored in our `Base&/*`.

`Aside 3`_
----------

This is precisely where `virtual` comes in. Adding it in our new example:

.. code:: cpp

  #include <iostream>

  struct A {
    int a{12};
    virtual void print(std::ostream &o) const { o << "A [a: " << a << "]"; }
    friend std::ostream &operator<<(std::ostream &o, const A &self) {
      self.print(o);
      return o;
    }
  };

  struct B : public A {
    int b{13};
    virtual void print(std::ostream &o) const override {
      o << "B [a: " << a << ", b: " << b << "]";
    }
  };

  struct C : public A {
    int c{14};
    virtual void print(std::ostream &o) const override {
      o << "C [a: " << a << ", c: " << c << "]";
    }
  };

NOTE: `friend` methods cannot be `virtual`, only member methods can, hence why we have to reorganize our code a bit. First we can observe that:

.. code:: cpp

  // ...
  int main() {
    A a;
    B b;
    C c;
    std::cout << "sizeof(a) = " << sizeof(a) << ", sizeof(b) = " << sizeof(b)
              << ", sizeof(c) = " << sizeof(c) << '\n';
  }

yields

::

  sizeof(a) = 16, sizeof(b) = 16, sizeof(c) = 16

Gone are the days where `a` had size 4 and `b` (and `c`) had size 8. We used witchcraft and were rewarded as such. Lets try to ask our friend `gdb` what the hell happened.

:: 

  (gdb) p a
  $4 = {_vptr.A = 0x555555557d38 <vtable for A+16>, a = 12}

and we can see that in fact, `a` didn't just eat too much ice cream. There's some `vptr` in there. Still, why is `a` so *fat*

::

  (gdb) x/16b &a
  0x7fffffffdd60:	0x38	0x7d	0x55	0x55	0x55	0x55	0x00	0x00
  0x7fffffffdd68:	0x0c	0x00	0x00	0x00	0xff	0x7f	0x00	0x00

Ok, we can first see the address of the `vptr` (in big or little Endian (i can never remember) so you have to read it backwards) which occupies 8 bytes (on 64 bits platforms). And on this fascinating aside we've also discovered `padding`: because the largest data member has an alignment of `8`, the struct will be 8 bytes aligned and thus 4 extra bytes of padding are added after `12`, which is `0x0000000c`. Ok, we are now a bit more confident in the sorcery. This theory nicely correlates with our observations for `b` (or `c`):

::

  (gdb) x/16b &b
  0x7fffffffdd70:	0x20	0x7d	0x55	0x55	0x55	0x55	0x00	0x00
  0x7fffffffdd78:	0x0c	0x00	0x00	0x00	0x0d	0x00	0x00	0x00

we still see a `vptr`, `A::a` and `B::b` (`0x0000000d`). Great. So finally, can we talk about this `vptr` non sense? If we print all addresses for each value, we can observe they're *all different*:

::

  (gdb) x/x &a
  0x7fffffffdd60:	0x55557d38
  (gdb) x/x &b
  0x7fffffffdd70:	0x55557d20
  (gdb) x/x &c
  0x7fffffffdd80:	0x55557d08

So we've discovered the pointer to the `vtable` which gets automatically generated by the compiler when a class uses `virtual` anywhere in its definition. Since each `virtual` type has its own `vptr` to its own `vtable`, at run time, no matter the `Base&/*` received, the code knows it can look up the memory location 0 of the pointed-to object to find another pointer to its `vtable` and follow it to an array of methods it can invoke for this type specifically. Note that only `virtual` functions would be in that table, as all other member functions take in a known-at-compile-time type and are stored in the `text` section of the binary. I guess there are 2(?) solutions to any problems: indirection and caching. This sounds like it might be a thing already.

So to drive the point home, can we invoke this `vtable` ourselves? First, lets go back to our previous example and see if our problems are really solved:

.. code:: cpp

  // ...
  int main() {
    {
      B b;
      A &a = b;
      std::cout << a << '\n';
    }
    {
      C c;
      A &a = c;
      std::cout << a << '\n';
    }
  }

yields

::

  B [a: 12, b: 13]
  C [a: 12, c: 14]

Ok, it works. Great. So now really *REALLY* driving the point home: can we manually call the `vtable`, since we know what it is and where it is. The answer is yes, but this is UB in many different ways. Keeping `A` as before but slightly modifying `B` and introducing our very own `VTable`:

.. code:: cpp

  struct B : public A {
    int b{13};
    virtual void print(std::ostream &o) const override {
      o << "B [a: " << a << ", b: " << b << "]";
    }
  };

  struct VTable {
    using TestFn = void(const void *);
    using PrintFn = void(const void *, std::ostream &);
    TestFn *test;
    PrintFn *print;
  };


I think there are many ways to get this to work, but for me this is what made the most sense as i think its likely the compiler generates something like that -- or an array of pointers, but what's the difference really? Notice that the actual type the function takes *doesn't matter*. It's neither `const A*` of `const B*` (although it could and would be better to have some kind of type safety when invoking the `VTable` functions), the reason being that at runtime the passed-in pointer is (I assume) cast back into the type that is holding the `vptr` pointing to this `VTable`. Note that we would need different `VTable` implementations if `B` defined `virtual` functions that are not defined in `A`. Lets first test with `B`:

.. code:: cpp

  // ...
  int main() {
    B b;
    A &a = b;

    auto &vtable = **reinterpret_cast<VTable **>(&a);
    vtable.test(&a);
    vtable.print(&a, std::cout);
    std::cout << '\n';
  }


Lets break down what's happening here:
1. we hid `b` under `&a`
2. we know that at offset 0 of `b`, there is a pointer to B's vtable
3. by casting the stack variable `a` as a pointer-to-a-pointer-to-a-vtable, we can dereference it twice to treat offset 0 as a pointer and dereference that pointer
4. this gives us a reference to `B`'s vtable through our helper `VTable` struct
5. finally, we can invoke this on `a`, which is really just pointing to a `B`

and we get the output:

::

  test
  B [a: 12, b: 13]


Incredible. We can also validate some of our assumptions by testing a few extra behaviors:

.. code:: cpp

  int main() {
    A a;
    auto &vtable = **reinterpret_cast<VTable **>(&a);
    B b;
    vtable.test(&b);
    vtable.print(&b, std::cout);
    std::cout << '\n';
  }

which yields

::
  
  test
  A [a: 12]

The point I'm making here is that despite calling methods from `a`'s vtable on `b`, we got the behavior as if we passed `a`. Of course, that is only the case because `B` derives from `A`. Bringing back our friend `C` from the abyss, we can go wilder

.. code:: cpp

  int main() {
    C c;
    auto &vtable = **reinterpret_cast<VTable **>(&c);
    B b;
    vtable.test(&b);
    vtable.print(&b, std::cout);
    std::cout << '\n';
  }
    
Here we are doing truly evil things and using `C`'s vtable on `B`. What will happen (running with ASAN and UBSAN on, debug build)?

::

  test
  slicing.cpp:23:38: runtime error: member access within address 0x7ffef4ec1650 which does not point to an object of type 'C'
  0x7ffef4ec1650: note: object is of type 'B'
   37 7f 00 00  48 4c da dc f1 55 00 00  0c 00 00 00 0d 00 00 00  40 69 42 16 37 7f 00 00  33 cd 2a 16
                ^~~~~~~~~~~~~~~~~~~~~~~
                vptr for 'B'
  C [a: 12, c: 13]

  =================================================================
  ==383821==ERROR: LeakSanitizer: detected memory leaks


Fascinating. This marvellous UB sauce is kind of working? You can see it invoking `C`'s `print` function but the value for the data member is wrong. That said, `B` and `C` have the same memory layout, which means it just took `B::b` and shoved it in there. Here's another interesting one:

.. code:: cpp

  int main() {
    VTable *vtable_ptr;
    {
      A a;
      vtable_ptr = *reinterpret_cast<VTable **>(&a);
    }
    B b;
    vtable_ptr->test(&b);
    vtable_ptr->print(&b, std::cout);
    std::cout << '\n';
  }

Again, we know that the instances of classes with `virtual` functions only store pointers to vtables, but this "proves" it: our `VTable*` outlives `a` and this code works and prints the correct output we had before.


That was a lot of asides.

`Multiple types: templating approach`_
--------------------------------------
Going back to the code we had years ago, we can make the following change to support any *conforming* type (and we could use C++20 concepts too!):

.. code:: cpp

  struct Consumer {
    template <class Printable> void process(Printable message) const {
      message.print();
    }
  };

Notice how we are back with our good old value semantics. Now the message types would look like this:

.. code:: cpp

  struct Message {
    std::string value;
    explicit Message(std::string &&_value) : value(std::move(_value)){};
    void print() const { std::cout << "Message: " << value << std::endl; }
  };

  struct Dummy {
    void print() const { std::cout << "Dummy" << std::endl; }
  };

and the API difference can be seen clearly in our main:

.. code:: cpp

  int main() {
    Consumer consumer;
    consumer.process(Message{"Mordor"});
    consumer.process(Dummy{});
  }

which gives:

::

  Message: Mordor
  Dummy

So far, we seemed to have accomplished three things: there is less code, we kept pass by value and this code is also more performant since the templated function overloads are generated at compile time.

Calling `virtual` methods is more costly than calling regular functions because it has extra levels of indirection (read the pointer to the `vtable <https://www.learncpp.com/cpp-tutorial/the-virtual-table/>`__, find the method inside it and then call it). Most virtual calls also limit the compiler's ability to `inline` the function, i.e. just insert the operations from the function without involving a call, pushing and popping things on the stack, etc.

So, what next? Lets now assume we might want to buffer a bunch of messages before processing them, such that we want to store incoming messages of varying types in a container.

`Adding an inbox`_
------------------

This is where the previous templating approach falls apart, to store heterogenous types within a collection, we either need inheritance, in which case the same trick as for function calls work, or something like `std::variant`. However variants are signficantly more cumbersome in that they require to use some visitor function or for us to know which type we want to get out of the variant.

In some cases this is perfectly fine, but here it won't do. Let's revert to our inheritance-based code and see what it would look like with an inbox:

.. code:: cpp

  struct Consumer {
    using PrintablePtr = std::unique_ptr<Printable>;
    std::queue<PrintablePtr> inbox;
    void put(PrintablePtr &&message) { inbox.push(std::move(message)); }
    void operator()() {
      while (!inbox.empty()) {
        auto message = std::move(inbox.front());
        inbox.pop();
        process(std::move(message));
      }
    }
    // ...
  };

Here the only differences are that we defined a queue that stores `unique_ptr`s to our `Printable` base class and we provided a `put` method to receive those pointers and an `operator()` method to consume everything in our inbox.

We choose to store `unique_ptr` because only our `Consumer` instance should have access, and we want memory to be deallocated automatically for us.

The main can then be changed to:

.. code:: cpp

  int main() {
    Consumer consumer;
    consumer.put(std::make_unique<Message>("hi"));
    consumer.put(std::make_unique<Message>("hi again"));
    consumer.put(std::make_unique<Dummy>());
    consumer();
  }

and as usual we get

::

  Message: hi
  Message: hi again
  Dummy!

But we've introduced another problem, that is the caller is responsible for providing us a `unique_ptr`. Furthermore, let us consider even more generic messages.


`The leaky interface`_
----------------------

What if we now replaced `Consumer::process` such that it merely delegates to `std::cout`. It's a contrived example, but such contrived examples actually exists in real code, like within a task runner for example, in which case our consumer could receive `functors` (i.e. callables).

Lets begin by highlighting what's the change for the `Consumer` class:

.. code:: cpp

  struct Consumer {
    ...
    static void process(PrintablePtr message) {
      std::cout << *message << std::endl;
    }
  };

Right away we can realize that `print` is now an implementation detail *for* `Printable` and not a strict reuirement anymore. It would also make sense for us to support *any* type which has an `operator<<` defined for `std::cout` that could be a valid message, such as `std::string` for example.

To get the code to compile, we need to make a few changes to our classes as well:

.. code:: cpp

  struct Printable {
    virtual ~Printable() = default;
    virtual std::ostream &print(std::ostream &o) const = 0;
    friend std::ostream &operator<<(std::ostream &o, const Printable &p) {
      return p.print(o);
    }
  };

  struct Message : public Printable {
    std::string value;
    explicit Message(std::string &&_value) : value(std::move(_value)){};
    std::ostream &print(std::ostream &o) const {
      o << "Message: " << value;
      return o;
    }
  };

  struct Dummy : public Printable {
    std::ostream &print(std::ostream &o) const {
      o << "Dummy!";
      return o;
    }
  };


We now provide an `operator<<` in our base class and rely on our derived classes' `print` method, which now receives and `ostream&` to provide the required logic. *Note:* `friend` and `virtual` don't mix, which is why we have to do this. Cool.

Wrapping up, we can keep the same `main` as before and run it to get the same output:

::

  Message: hi
  Message: hi again
  Dummy!

So we've still got 2 issues to address: we can't use proper value semantics and our code can't accept types that aren't derived classes of `Printable` even though they might fulfill the requirements of our contract.

`Aside 3: adapter classes`_
---------------------------

We previously mentioned our current model breaks when we want to use types that
already fulfill our contract but don't derive from our base class.

The simplest solution is to provide an `adapter` class which delegates to whatever
functionality that is already provided by the type.

In fact, our `Message` struct is so simple, it's pretty much an adapter for `std::string`, but for completeness:
`std::string`:

.. code:: cpp

  struct StringAdapter : public Printable {
    std::string value;
    explicit StringAdapter(std::string &&_value) : value(std::move(_value)){};
    std::ostream &print(std::ostream &o) const {
      o << value;
      return o;
    }
  };

then `StringAdapter` can be used as a drop-in replacement wherever we would want to use a regular `string`:

.. code:: cpp

  consumer.put(std::make_unique<StringAdapter>("ok"));

`A better solution: runtime concepts`_
---------------------------------------

Resuming from the inbox section code, lets now focus on how we can provide
`value semantics` to our user. We could start by trying to somehow hide the fact
we are heap allocating the objects, i.e. storing `unique_ptrs`:

.. code:: cpp

  struct Consumer {
    using PrintablePtr = std::unique_ptr<Printable>;
    std::queue<PrintablePtr> inbox;
    template <typename T> void put(T &&t) {
      inbox.push(std::make_unique<PrintableImpl<T>>(std::forward<T>(t)));
    }
    void operator()() {
      while (!inbox.empty()) {
        process(std::move(inbox.front()));
        inbox.pop();
      }
    }
    template<typename T>
    static void process(T&& message) { message->print(); }
  };

we're now taking care of creating the `unique_ptr` inside the `put` method and
simply `perfect forward` the user input. In the process, we changed `process` to
be take a `forwarding reference` as well since it should also work if a reference
is passed. We also introduce a `PrintableImpl` which is there to provide polymorphism
and we changed `Consumer::process` accordingly.

This is effectively the interface we were looking for, but lets see what `PrintableImpl`
looks like:

.. code:: cpp

  template <typename T> struct PrintableImpl : public Printable {
    T object;
    PrintableImpl(T &&t) : object(std::forward<T>(t)){};
    void print() const override { std::cout << object << '\n'; }
  };

it's a wrapper around the user-supplied object of type `T` which inherits from
`Printable` and delegates to the method we expect the type `T` to provide, all
of that without requiring any `T` to know about `Printable`!

So not only do we now have value semantics, we also do not need inheritance and
the code will work for any type as long as they fulfill the contract:

.. code:: cpp

  struct Message {
    std::string value;
    friend std::ostream &operator<<(std::ostream &o, const Message &message) {
      o << "Message: " << message.value;
      return o;
    }
  };

  struct Dummy {
    friend std::ostream &operator<<(std::ostream &o, const Dummy &) {
      o << "Dummy!";
      return o;
    }
  };

and we can see it in action:

.. code:: cpp

  int main() {
    Consumer consumer;
    consumer.put(Message{"runtime"});
    consumer.put(Message{"concepts"});
    consumer.put(Dummy());
    consumer.put("work");
    consumer.put(0);
    consumer();
  }

and we get:

::

  Message: runtime
  Message: concepts
  Dummy!
  work
  0

to see how crazy flexible this approach is, we can even feed the `Consumer` to itself, provided it implements an `operator<<`:

.. code:: cpp

  struct Consumer {
    using PrintablePtr = std::unique_ptr<Printable>;
    std::queue<PrintablePtr> inbox;
    template <typename T> void put(T &&t) {
      inbox.push(std::make_unique<PrintableImpl<T>>(std::forward<T>(t)));
    }
    void operator()() {
      while (!inbox.empty()) {
        process(std::move(inbox.front()));
        inbox.pop();
      }
    }
    template <typename T> static void process(T &&message) { message->print(); }
    friend std::ostream &operator<<(std::ostream &o, const Consumer &consumer) {
      o << "Consumer with " << consumer.inbox.size() << " message(s)!";
      return o;
    }
  };

and we can tweak the `main`:

.. code:: cpp

  int main() {
    Consumer consumer;
    consumer.put(consumer);
    consumer.put(Message{"runtime"});
    consumer.put(Message{"concepts"});
    consumer.put(Dummy());
    consumer.put("work");
    consumer.put(0);
    consumer.put(consumer);
    consumer();
  }

and get

::

  Consumer with 7 message(s)!
  Message: runtime
  Message: concepts
  Dummy!
  work
  0
  Consumer with 1 message(s)!

at first we see `7` messages because at the time `operator()` is called, `Consumer` holds 7 messages. The last time it prints `1` because the `Consumer` itself is the only object within its inbox.

When I first saw Sean Parent's talk this absolutely blew my mind. Louis Dionne (`Dyno`'s author) also has a tremendous talk about the `Dyno` library and further expands on some ideas from Sean's talk.

One of the downsides of this approach however is that it makes it unclear what the expected API for the user-defined types is, as opposed to inheritance where it's clear which functions must be overridden.

`Aside 4: hiding the details`_
------------------------------

Since it's not necessary for user-defined types to know about our abstract class, a common approach is to nest those definitions inside the class which uses runtime concepts itself:

.. code:: cpp

  struct Consumer {
  private:
    struct Printable {
      virtual ~Printable() = default;
      virtual void print() const = 0;
    };

    template <typename T> struct PrintableImpl : public Printable {
      T object;
      PrintableImpl(T &&t) : object(std::forward<T>(t)){};
      void print() const override { std::cout << object << '\n'; }
    };

  public:
    using PrintablePtr = std::unique_ptr<Printable>;
    std::queue<PrintablePtr> inbox;
    template <typename T> void put(T &&t) {
      inbox.push(std::make_unique<PrintableImpl<T>>(std::forward<T>(t)));
    }
    void operator()() {
      while (!inbox.empty()) {
        process(std::move(inbox.front()));
        inbox.pop();
      }
    }
    template <typename T> static void process(T &&message) { message->print(); }
    friend std::ostream &operator<<(std::ostream &o, const Consumer &consumer) {
      o << "Consumer with " << consumer.inbox.size() << " message(s)!";
      return o;
    }
  };

throughout this whole post we didn't really care about providing the right access modifiers for all our types and simply used `struct` s everywhere to make things easier and focus on the core logic of runtime concepts, but this would be considered a better approach.

`Extra bits: C++20 concepts`_
-----------------------------

We can make use of C++20 concepts in our `PrintableImpl` to try to provide compile-time informations to our users as to what the contract is:

TODO!
