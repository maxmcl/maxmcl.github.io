The `runtime concept` idiom in C++
==================================
:date: 2022-06-02
:cover: {static}/static/1200.jpg
:summary: Exploring the runtime concept idiom
:tags: C++, software development
:hide_summary: True

Notes on the runtime concept idiom, aka [type erasure](https://en.wikibooks.org/wiki/More_C%2B%2B_Idioms/Type_Erasure)

.. contents::

\

`Polymorphism and runtime concepts`_
------------------------------------
I stumbled upon this while watching
[one of Sean Parent's amazing talks](https://www.youtube.com/watch?v=QGcVXgEVMJg)
and later realized there were lots of 
[writeups](https://gracicot.github.io/conceptmodel/2017/09/13/concept-model-part1.html),
discussions and even [libraries](https://github.com/ldionne/dyno) on the subject.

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

Can we implement a pass-by-value version by getting making the base class not virtual?

`Aside 2`_
-----------

So why does passing a reference (or pointer) to the base class work?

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

Calling `virtual` methods is more costly than calling regular functions because it has extra levels of indirection (read the pointer to the [`vtable`](https://www.learncpp.com/cpp-tutorial/the-virtual-table/), find the method inside it and then call it). Most virtual calls also limit the compiler's ability to `inline` the function, i.e. just insert the operations from the function without involving a call, pushing and popping things on the stack, etc.

So, what next? Lets now assume we might want to buffer a bunch of messages before processing them, such that we want to store incoming messages of varying types in a container.

`Adding an inbox`_
------------------


`A working solution`_
---------------------

`More problems`_
----------------

TODO: use operator<<

`A perfect solution: runtime concepts`_
---------------------------------------

TODO: use operator<<

.. code:: cpp

  #include <iostream>
  #include <memory>
  #include <queue>

  struct Message {
    std::string value;
  };

  void print(const Message &message) {
    std::cout << "Message: " << message.value << std::endl;
  }

  struct Dummy {};
  void print(const Dummy &) { std::cout << "Dummy!" << std::endl; }

  struct Printable {
    virtual ~Printable() = default;
    virtual void print() const = 0;
  };

  template <typename T> struct PrintableImpl : public Printable {
    T object;
    PrintableImpl(T t) : object(std::move(t)){};
    void print() const override { ::print(object); }
  };

  struct Consumer {
    using PrintablePtr = std::unique_ptr<Printable>;
    std::queue<PrintablePtr> inbox;
    template <typename T> void put(T t) {
      inbox.push(std::make_unique<PrintableImpl<T>>(std::move(t)));
    }
    void operator()() {
      while (!inbox.empty()) {
        process(std::move(inbox.front()));
        inbox.pop();
      }
    }
    static void process(PrintablePtr message) { message->print(); }
  };

  int main() {
    Consumer consumer;
    consumer.put(Message{"hi"});
    consumer.put(Message{"hi again"});
    consumer.put(Dummy());
    consumer();
  }

and the corresponding output:

::

  Message: hi
  Message: hi again
  Dummy!
