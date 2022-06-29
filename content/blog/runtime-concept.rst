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

There are two natural solutions to this problem in C++: the first is `polymorphism` through inheritance and the second is `templating`.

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
    void print() const { std::cout << "Message: " << value << std::endl; }
  };

  struct Dummy : public Printable {
    void print() const { std::cout << "Dummy" << std::endl; }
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

Can we implement a pass-by-value version by getting making the base class not virtual? No, an actual base class object would be constructed from the subclasses and then it would be impossible to call the subclasses methods. It only works through `references` or `pointers` to the base class.

`Aside 2`_
-----------

So why does passing a reference (or pointer) to the base class work? It's because of a mechanism known as `dynamic binding`, which allows any derived type to be used through a ref or pointer to the base class. This implies that the actual type passed to the method is not known at compile time, for example `process` expects a `Printable&` at compile time but receives a `Message` or a `Dummy` at runtime.

However, there must be a type defined at compile time such that the compiler can do it's business. This is where the base class comes in and ensures a standardized API for all runtime objects it might receive.

`dynamic_cast` is an interesting method that allows a base class object to be casted into a derived type by performing a runtime check, i.e. if the actual object which pretends to be a `BaseClass&` is the type asked by the user. Furthermore, we could avoid safety checks completely by using a `static_cast` to force it into a derived type, but this could obviously cause a variety of errors.

`Multiple types: templating approach`_
--------------------------------------
Going back to the code we previously had, we can make the following change to support any *conforming* type (and we could use C++20 concepts too!):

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
