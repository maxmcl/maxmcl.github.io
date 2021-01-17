Feed-forward neural network — Implemented from scratch
######################################################
:date: 2018-11-20
:cover: {static}/static/backprop.png
:summary: An implementation of a feedforward neural network for classification using Numpy 
:tags: machine learning
:hide_summary: True

-  This is (hopefully) a thorough derivation of how to compute the
   gradients of a neural net using backpropagation and how to implement
   gradient descent to train the network.
-  There are already tons of such derivations online, but I found that
   the ones I’ve seen were mainly focused on providing the
   implementation without going into detail on the math
-  This is intended for people who already know what are machine
   learning and neural networks and want to better understand how the
   backpropagation is used to compute gradients!
-  It should be noted that this implementation is **purely for academic
   purposes**, do not use Numpy to create neural nets.

.. contents::

\

Problem setting and forward pass
--------------------------------

Let’s assume we are building a simple feed-forward fully-connected
neural network classifier for the following multi-class classification
problem:

.. math::


   \begin{aligned}
       X \in \mathbb{R}^{M\times N}, & \quad \text{ where } x_i \in \mathbb{R}^M, \text{ meaning we have } N \text{ examples with } M \text{ features each.}\\
       Y \in \mathbb{R}^{K\times N}, & \quad \text{ where } y_i \in \mathbb{R}^K, \text{ meaning we have } N \text{ labels of } K \text{ classes/categories.} \\
   \end{aligned}

-  **NOTE 1:** I usually prefer to think of :math:`X` as a
   :math:`N\times M` matrix (as is usally required for libraries such as
   sklearn), but it’s somewhat easier to do the math that way for me.
   The choice of dimensions doesn’t really matter as long as it’s
   consistent throughout the derivations and the implementation.
-  **NOTE 2:** I will first derive the forward pass and the gradients
   for a neural network which takes a single example :math:`x_i` as an
   input and then show how it can be generalized to a variable number of
   examples :math:`n \in [1, N]`. In fact, no matter :math:`n`, the
   gradients are always computed on the basis of a single example and
   are then averaged over the :math:`n` examples.
-  **NOTE 3:** to avoid cluttering the notation, I will refer to generic
   :math:`x_i` and :math:`y_i` vectors as :math:`x` and :math:`y`. The
   superscript :math:`^{(i)}` will annotate different variables. The
   symbol :math:`^\intercal` signifies the transpose operation.

We assume a network with a single hidden layer with :math:`p` hidden
units and a ReLu activation function, going into a softmax layer and the
cross-entropy loss:

.. math::


   \begin{aligned}
       z^{(1)} = W^{(1)\intercal} x + b^{(1)}, & \quad \text{ where } W^{(1)} \in \mathbb{R}^{M\times p}, \ b^{(1)} \in \mathbb{R}^{p} \text{ and thus } z^{(1)} \in \mathbb{R}^{p} \\
       h^{(1)} = \mathrm{relu}(z^{(1)}), & \quad \text{ where relu is applied element-wise, hence } h^{(1)} \in \mathbb{R}^{p} \\ 
       z^{(2)} = W^{(2)\intercal} h^{(1)} + b^{(2)}, & \quad \text{ where } W^{(2)} \in \mathbb{R}^{p\times K}, \ b^{(2)} \in \mathbb{R}^{K} \text{ and thus } z^{(2)} \in \mathbb{R}^{K} \\ 
       \hat{y} = h^{(2)} = \mathrm{softmax}(z^{(2)}), & \quad \text{ where softmax is applied element-wise, hence } \hat{y} \in \mathbb{R}^{K} \\
   \end{aligned}

This whole process of propagating :math:`x` into the network up to the
softmax function that converts the last hidden state into a probability
is called a *forward pass*. We can then feed the probability vector to
the cross-entropy loss to evaluate the likelihood of prediction
:math:`\hat{y}` given the true label :math:`y`:

.. math::


   \mathcal{L}(y, \hat{y}) = -\sum_i^K y_i \log(\hat{y}_i), \quad \text{ where } \mathcal{L} \in \mathbb{R}

note that :math:`\hat{y}_i \in \mathbb{R}` is the predicted value of
belonging to the :math:`i`\ th class for the input :math:`x`. Simply
put, this loss gives smaller (note the negative sign) values when the
log probability of predicting class :math:`i` given the true class is
:math:`i`. In other words, it encourages the neural network to predict
high probabilities for the :math:`i^\text{th}` class when the ground
truth is the :math:`i^\text{th}` class.

At the time of doing a forward pass, we can think of the whole neural
network as a simple function of :math:`x`,
e.g. :math:`f(x): \mathbb{R}^m \to \mathbb{R}`. However, during
training, it is the various weights and biases of the neural network
that we will change/update/optimize/train to minimize the loss given an
example :math:`x`. Thus, at training time, we will think of the whole
neural network as :math:`f(W^{(1)}, b^{(1)}, W^{(2)}, b^{(2)}\, |\, x)`
for our specific case.

Computing the gradient using backpropagation
--------------------------------------------

It is much easier to compute the derivatives using scalars than the
matrix-vector notation, so I’ll start by showing a general result for a
single variable and then write the expression of the gradient/Jacobian
in matrix-vector form. I will use the notation

.. math::


       \nabla_x f = \begin{bmatrix}
                    \frac{\partial f}{\partial x_1} \\
                    \frac{\partial f}{\partial x_2} \\
                    \vdots \\
                    \frac{\partial f}{\partial x_{p-1}} \\
                    \frac{\partial f}{\partial x_p} \\
                    \end{bmatrix}

to represent the gradient of :math:`f(x) : \mathbb{R}^p \to \mathbb{R}`
with respect to :math:`x` (:math:`p` being an arbitrary dimension).
Similarly, when computing the Jacobian of
:math:`f(x) : \mathbb{R}^p \to \mathbb{R}^m` for arbitrary :math:`p, m`,
I will use the notation

.. math::


       J_x(f) = \begin{bmatrix}
                \frac{\partial f_1}{\partial x_1} & \frac{\partial f_1}{\partial x_2} & \dots &  \frac{\partial f_1}{x_{p-1}}  &  \frac{\partial f_1}{\partial x_p} \\
                \vdots & \ddots & \dots & \ddots & \vdots \\
                \frac{\partial f_m}{\partial x_1} & \frac{\partial f_m}{\partial x_2} & \dots & \frac{\partial f_m}{x_{p-1}} &  \frac{\partial f_m}{\partial x_p} \\
                \end{bmatrix}

to represent the Jacobain of :math:`f` w.r.t. :math:`x`, where
:math:`x_i` and :math:`f_j` denote the :math:`i^\text{th}` and
:math:`j^\text{th}` components of vectors :math:`f` and :math:`x`
respectively.

The benefit of using backpropagation/chain rule is that gradients of
arbitrairly complex functions can be computed easily by “stacking”
analytical gradients of smaller blocks. Hence, we merely have to derive
the analytical gradients for each individual “block” of the neural net
to be able to compute the gradient w.r.t. any parameter in the net. This
idea is at the heart of deep learning frameworks and automatic
differentiation libraries, where even the most basic operators have
gradient operations.

For instance, in our case, the derivative of the loss with respect to
:math:`w^{(2)}_{ij} \in \mathbb{R}`, the weight connecting the
:math:`i`\ th softmax unit to the :math:`j`\ th hidden state, can be
computed by using backprop such that:

.. math::


           \frac{\partial\mathcal{L}}{\partial w^{(2)}_{ij}} = %
           \Big[J_{W^{(2)}}(z^{(2)})^\intercal \ J_{z^{(2)}}(h^{(2)})^\intercal \ \nabla_{h^{(2)}}\mathcal{L}\Big]_{ij},

where the subscript :math:`_{ij}` represents the :math:`(i, j)`
component of the matrix (more on this later in the implementation part,
but it is quite convenient to have the gradient as the same shape as the
variable).

This is a direct application of the chain rule and illustrates the power
of backprop: without knowing the analytical value of
:math:`\frac{\partial\mathcal{L}}{\partial w^{(2)}_{ij}}`, we are still
able to compute it. Without backprop, **analytical gradients would have
to be derived by hand and implemented everytime the architecture of the
network is changed**, e.g. additional layers, different activation
functions and losses!

As a final note, even though we have to compute Jacobians to understand
what are the analytical derivatives with respect to each parameter of
the net, in practice we don’t even have to form those matrices; it
suffices to be able to compute a vector product with those matrices.
This is quite useful as forming those matrices generally requires a lot
more memory than simply computing a matrix-vector product.

As mentioned previously, we will now take each “block” that forms the
neural network and compute the gradient with respect to any *input* of
the block that might depend on the parameters of the net
:math:`W^{(1)}, \ b^{(1)}, \ W^{(2)}` or :math:`b^{(2)}`. Note that if
an input doesn’t depend on a parameter, its derivative with respect to
that same parameter will be 0 and we thus don’t need to take it into
account.

1. Computing the derivative of the loss w.r.t the prediction :math:`\hat{y}`
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Since the loss depends on :math:`\hat{y}` which is a function of the
parameters, we have to compute the gradient w.r.t. :math:`\hat{y}`. I
will use :math:`j` to denote components of a generic
:math:`\hat{y} \in \mathbb{R}^k` such that
:math:`\hat{y}_j \in \mathbb{R}`. Deriving w.r.t. :math:`\hat{y}_j`
yield:

.. math::


       \frac{\partial\mathcal{L}}{\partial\hat{y}_j} = -\frac{\partial}{\partial\hat{y}_j}\sum_i^K y_i \log(\hat{y}_i),

because :math:`y` doesn’t depend on :math:`\hat{y}`

.. math::


       = -\sum_i^K y_i \frac{\partial}{\partial\hat{y}_j}\log(\hat{y}_i)

and only the :math:`j`\ th component of the sum will be non null with
respect to :math:`\hat{y}_j`:

.. math::


      = -\frac{y_j}{\hat{y}_j}.

Since the previous expression is true :math:`\forall \ j`, we conclude
that the gradient :math:`\nabla_{\hat{y}}l \in \mathbb{R}^K` is simply:

.. math::


       ~\\
       \nabla_{\hat{y}} l = -\frac{y}{\hat{y}}

where the division is applied element-wise.

2. Computing the Jacobian of the softmax activation w.r.t. to a pre-activation :math:`z`
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Since the generic softmax :math:`h(z) : \mathbb{R}^q \to \mathbb{R}^q`
depends on :math:`z`, which will itself depend on various parameters
:math:`W` and :math:`b`, we have to compute its Jacobian matrix. Note
that if the softmax is used right before the loss function, we would
have :math:`q = K`, the number of classes.

By the definition of the softmax, we have:

.. math::


       h_i = \frac{\exp(z_i)}{\sum_c \exp(z_c)} \quad \ \in \ \mathbb{R}

and thus

.. math::


       \frac{\partial h_i}{\partial z_j} = \frac{\partial}{\partial z_j} \exp(z_i)\left(\sum_c \exp(z_c)\right)^{-1}

Since any :math:`h_i` depends on all the values in :math:`z` because of
the denominator, but only on :math:`z_j` in the numerator, we have to
consider two cases: :math:`i = j` and :math:`i \neq j`. First, for
:math:`i = j`,

.. math::


       \frac{\partial h_i}{\partial z_i} =  \frac{\partial}{\partial z_i} \exp(z_i)\left(\sum_c \exp(z_c)\right)^{-1}

using the product rule and substituing by :math:`h_i` we obtain:

.. math::


       \begin{aligned}
           & = \exp(z_i)\left(\sum_c \exp(z_c)\right)^{-1} - \exp(z_i)^2\left(\sum_c \exp(z_c)\right)^{-2} \\
           & = h_i \cdot (1 - h_i).
       \end{aligned}

For :math:`i \neq j`, we obtain:

.. math::


       \begin{aligned}
           \frac{\partial h_i}{\partial z_j}\Big|_{j\neq i} & =  \frac{\partial}{\partial z_j} \exp(z_i)\left(\sum_c \exp(z_c)\right)^{-1} \\
           & = -\exp(z_i)\exp(z_j)\left(\sum_c \exp(z_c)\right)^{-2} \\
           & = -h_i \cdot h_j.
       \end{aligned}

Thus, for a generic case, :math:`J_z(h) \in \mathbb{R}^{q\times q}` is a
square matrix such that:

.. math::


       J_z(h) = \begin{bmatrix}
                    h_1(1-h_1) & \dots & -h_1h_k \\
                    \vdots & \ddots & \vdots \\
                    -h_kh_1 & \dots & h_k(1-h_k) \\
                \end{bmatrix}

2B. Compute the gradient of the loss w.r.t to a pre-activation :math:`z`
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Using the two definitions derived above, there is actually a clean and
concise expression for the gradient of the loss with respect to the
pre-activation :math:`z` when the output is a softmax,
i.e. :math:`\hat{y} = h = \mathrm{softmax}(z)`. Using the chain rule and
substituing the expressions above:

.. math::


       \begin{aligned}
       \nabla_z\mathcal{L} & = J_z(h)^\intercal \nabla_h \mathcal{L}\\
           & = \begin{bmatrix}
                   h_1(1-h_1) & \dots & -h_1h_k \\
                   \vdots & \ddots & \vdots \\
                   -h_kh_1 & \dots & h_k(1-h_k) \\
               \end{bmatrix}
               \begin{bmatrix}
                   \frac{-y_1}{h_1} \\
                   \vdots \\
                   \frac{-y_k}{h_k} \\
               \end{bmatrix} \\
          & = \begin{bmatrix}
                  -y_1 + y_1h_1 + \dots + y_kh_1\\
                  \dots \\
                  -y_k + y_kh_k + \dots + y_kh_k
              \end{bmatrix}\\
          & = \begin{bmatrix}
                  -y_1 + h_1(\sum_c y_c)\\
                  \dots \\
                  -y_k + h_k(\sum_c y_c)
              \end{bmatrix}\\
          & = h - y = \hat{y} - y
       \end{aligned}

because :math:`\sum_c y_c = 1` by definition, e.g. for each example
:math:`x` there is only one component of :math:`y` that is 1.

This already shows why it’s not necessary to form the Jacobian matrix
explicitly and that we merely need to be able to compute products with
it. It also shows how we can benefit from backprop even when deriving
analytical gradients!

3. Jacobian of a pre-activation with respect to weights and biases
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Once again suppose a generic pre-activation
:math:`z(h) = W^\intercal h + b` such that
:math:`z(h) :\mathbb{R}^q \to \mathbb{R}^p`, where the previous layer
has :math:`q` units and the current layer has :math:`p` units, such that
this expression will be valid for any pre-activation. Since the
pre-activation is a function of :math:`W` and :math:`b`, we have to
compute its Jacobian w.r.t. to :math:`W` and :math:`b`. However, since
this pre-activation might occur *deep* in the network, it is also
possible that :math:`h` depends on earlier parameters :math:`W` and
:math:`b`, i.e. the cases where :math:`h` is not :math:`x`. Hence, we
should also compute the Jacobian w.r.t. to :math:`h`.

Computing the derivative with respect to the biases is straightfoward
since :math:`b_i` only changes the value of :math:`z_i`:

.. math::


   \frac{\partial z_i}{\partial b_j} = %
   \begin{cases}
       1, & i = j \\
       0, & i \neq j
   \end{cases}

Leading to the Jacobian :math:`\in \mathbb{R}^{p\times p}`:

.. math::


   J_b(z) = I_p

where :math:`I_p` denotes the :math:`p \times p` identity matrix.

Computing the Jacobian w.r.t. weights is slightly more involved, but by
expanding the definition of :math:`z_i`, we can observe that

.. math::


   z_i = w_{i1} h_1 + w_{i2} h_2 + \dots + w_{ik} h_k + b_i.

Hence, if we derive :math:`z_i` with respect to :math:`w_{jk}` such that
:math:`i = j`, this leads to :math:`h_k`. On the other hand, if
:math:`i \neq j`, we would get 0. Mathematically:

.. math::


   \frac{\partial z_i}{\partial w_{jk}} = %
   \begin{cases}
       h_k, & j = i, \ \forall \ k \\
       0, & j \neq i, \ \forall \ k.
   \end{cases}

This part is kind of hard to see (and writing a sample of the Jacobian
helps), but from this expression we can conclude that the Jacobian
:math:`\in \mathbb{R}^{p\times(p\times q)}` can be expressed as a
Kronecker product of the hidden state :math:`h` and an identity matrix:

.. math::


       J_W(z) = h^\intercal \otimes I_p

where :math:`\otimes` denotes the Kronecker product.

One final thing worth nothing is that reshaping the product
:math:`J_W(z)^\intercal x`, with :math:`x \in \mathbb{R}^p` a generic
vector, as a :math:`q \times p` matrix is equivalent to computing:

.. math::


       \mathrm{reshape}\left(J_W(z)^\intercal x \text{ as } q\times p\right) = h \ x^\intercal \quad \in \mathbb{R}^{q\times p}

Finally, we also need to compute the Jacobian of a pre-activation w.r.t
the previous hidden state :math:`h`, e.g. when computing the gradient
w.r.t. :math:`W^{(1)}`. It is easy to see that:

.. math::


       \frac{\partial z_i}{\partial h_j} = w_{ij} \ \forall \ i, \ j,

which means that the Jacobian :math:`\in \mathbb{R}^{q\times p}` is
simply

.. math::


       J_h(z) = W^\intercal

the weights of the current pre-activation.

4. Jacobian of the ReLu activation w.r.t the pre-activation
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Suppose a generic activation
:math:`h = \mathrm{relu}(z) \ \mathbb{R}^p \to \mathbb{R}^p` where
:math:`z` depends on parameters of the net such that we must once again
compute a Jacobian matrix. By definition of the relu and since the
:math:`i`\ th component of :math:`h` only depends on the :math:`i`\ th
component of :math:`z`, the derivation is straightforward:

.. math::


       \frac{\partial h_i}{\partial z_j} = %
       \begin{cases}
           \begin{cases}
               1, & z_j \geq 0, \\
               0, & z_j < 0,
           \end{cases}
               & i = j, \\
           0, & i \neq j.
       \end{cases}

Using the notation :math:`1_{z_j}` to denote 1 if :math:`z_j \geq 0` and
0 otherwise, we can write the Jacobian
:math:`\in \mathbb{R}^{p\times p}` as:

.. math::


       J_z(h) = \begin{bmatrix}
                   1_{z_1} & 0 & \dots & 0 \\
                   0 & 1_{z_2} & \dots & 0 \\
                   0 & 0 & \ddots & \vdots \\
                   0 & 0 & \dots & 1_{z_p} \\
                \end{bmatrix}

which is an identity matrix with some 0s on the diagnonal. One final
thing to note is that the product of :math:`J_z(h)^\intercal x` with an
arbitrary vector :math:`x \in \mathbb{R}^p` can simply be written as

.. math::


       J_z(h)^\intercal x = x \odot 1_z \in \mathbb{R}^p

where :math:`\odot` denotes an elementwise (Hadamard) product, and
:math:`1_z` is applied elementwise on :math:`z`.

5. Gradient of the penalty function (optional)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This step is mandatory, but it should be noted that adding a penalty
function is quite simple given that the penalty term :math:`P(W)` is
merely added at the loss function level:

.. math::


   L(y, \hat{y}) = \mathcal{L}(y, \hat{y}) + P(W).

where :math:`P` represents any typical penalty, such as L1 or L2 norms.
For L2 (ridge) penalty, we can define the following generic expression
that assumes several weight matrices (note that the biases are typically
not penalized):

.. math::


   P(W) = \frac{\lambda}{2}\sum_i||W^{(i)}||^2

where :math:`\lambda` is a regularization coefficient (hyperparameter)
that I decided to include in the definition of :math:`P` and the
corresponding gradient with respect to :math:`W^{(i)}` is simply:

.. math::


   \nabla_W^{(i)} P = \lambda W^{(i)}

where :math:`W` can either be shaped as a vector or a matrix. In neural
nets, they are typicall shaped as matrices given that it is intuitive to
think of them as “maps” or “connections” between two successive layers.

Tying it all together
~~~~~~~~~~~~~~~~~~~~~

We now have everything we need in order to compute the gradient of the
loss with respect to all the parameters of the network, namely
:math:`W^{(2)}, b^{(2)}, W^{(1)}` and :math:`b^{(1)}`. Recall that, in
our case, :math:`\hat{y} = h^{(2)}`.

Starting with :math:`W^{(2)}`, we have:

.. math::


       \begin{aligned}
           \nabla_{W^{(2)}}\mathcal{L} & = J_{W^{(2)}}(z^{(2)})^\intercal \ J_{z^{(2)}}(h^{(2)})^\intercal \nabla_{h^{(2)}}\mathcal{L} \\
               & = J_{W^{(2)}}(z^{(2)})^\intercal ( h^{(2)} - y ) \\
               & = h^{(1)}( h^{(2)} - y )^\intercal
       \end{aligned}

using the expression derived in **2B** and the expression of product of
the Jacobian of a pre-activation w.r.t the weights from **3**. Note that
:math:`\hat{y} = h^{(2)}` because it is the output of the softmax.

:math:`b^{(2)}` is quite similar:

.. math::


       \begin{aligned}
           \nabla_{b^{(2)}}\mathcal{L} & = J_{b^{(2)}}(z^{(2)})^\intercal \ J_{z^{(2)}}(h^{(2)})^\intercal \nabla_{h^{(2)}}\mathcal{L} \\
               & = I_K ( h^{(2)} - y ) \\
               & = h^{(2)} - y.
       \end{aligned}

The expressions for :math:`W^{(1)}` and :math:`b^{(1)}` are a bit more
involved as they are lower/earlier in the network:

.. math::


       \begin{aligned}
           \nabla_{W^{(1)}}\mathcal{L} & = J_{W^{(1)}}(z^{(1)})^\intercal \ J_{z^{(1)}}(h^{(1)})^\intercal \
           J_{h^{(1)}}(z^{(2)})^\intercal \ J_{z^{(2)}}(h^{(2)})^\intercal \nabla_{h^{(2)}}\mathcal{L} \\
                   & = J_{W^{(1)}}(z^{(1)})^\intercal \ J_{z^{(1)}}(h^{(1)})^\intercal \
           J_{h^{(1)}}(z^{(2)})^\intercal (h^{(2)} - y) \\
                   & = J_{W^{(1)}}(z^{(1)})^\intercal \ J_{z^{(1)}}(h^{(1)})^\intercal \
           \underbrace{W^{(2)} (h^{(2)} - y)}_{v \in \mathbb{R}^p} \\
                   & = J_{W^{(1)}}(z^{(1)})^\intercal (v \odot 1_{z^{(1)}})\\
                   & = x (v \odot 1_{z^{(1)}})^\intercal
       \end{aligned}

substituing :math:`W^{(2)} (h^{(2)} - y)` by :math:`v` to avoid
cluttering the expression, plugging the definitions **2B, 3 and 4** and
noting that the input of the first pre-activation is :math:`x`. That was
a lot of work!

Note that caching intermediary results migth improve the performance a
lot!

Similarly for :math:`b^{(1)}`:

.. math::


       \begin{aligned}
           \nabla_{b^{(1)}}\mathcal{L} & = J_{b^{(1)}}(z^{(1)})^\intercal \ J_{z^{(1)}}(h^{(1)})^\intercal \
           J_{h^{(1)}}(z^{(2)})^\intercal \ J_{z^{(2)}}(h^{(2)})^\intercal \nabla_{h^{(2)}}\mathcal{L} \\
                   & = J_{b^{(1)}}(z^{(1)})^\intercal \ J_{z^{(1)}}(h^{(1)})^\intercal \
           J_{h^{(1)}}(z^{(2)})^\intercal (h^{(2)} - y) \\
                   & = J_{b^{(1)}}(z^{(1)})^\intercal \ J_{z^{(1)}}(h^{(1)})^\intercal \
           \underbrace{W^{(2)} (h^{(2)} - y)}_{v \in \mathbb{R}^p} \\
                   & = I_p (v \odot 1_{z^{(1)}})\\
                   & = (v \odot 1_{z^{(1)}}).
       \end{aligned}

Implementation
--------------

We now have everything it takes to implement a neural network. However,
this implementation that evaluates a single example at a time is far
from efficient as you will see. Skip to the next section for a fully
vectorized implementation.

We’ll define the net in a class using the architecture and activation
functions we defined previously. Note that we will fix the seed to make
sure the weights are initialized the same way. This will make our
results reproducible.

.. code:: ipython3

    import numpy as np
    import logging
    
    from abc import abstractmethod
    from abc import ABC

Since we will compare two implementations, I will first define a base
class that we will customize with forward pass, back prop and loss
methods. Note that those are different since in one case we are
processing all the examples one by one.

Note that I will use a sklearn-like API (without using the actual
classes for simplicity) since it has proven to be quite effective and
intuitive.

.. code:: ipython3

    class NeuralNetBase(ABC):
        def __init__(self, n_features, n_classes, n_units, n_epochs=10, batch_size=None, learning_rate=1e-2,
                     patience=20, reg_lambda=1e-4, threshold=0.5, debug=False, fix_seed=False, logger="default"):
            # To be able to compare the implementation, we had to option to fix the seeds
            None if not fix_seed else np.random.seed(1)
            self.W1 = np.random.rand(n_features, n_units)
            None if not fix_seed else np.random.seed(12)
            self.b1 = np.zeros((n_units, 1))
            None if not fix_seed else np.random.seed(123)
            self.W2 = np.random.rand(n_units, n_classes)
            None if not fix_seed else np.random.seed(1234)
            self.b2 = np.zeros((n_classes, 1))
            self.n_epochs = n_epochs
            self.h1 = None  # we will cache this hidden state
            self.ind_z1 = None  # cache the values from z1 that are geq 0 to compute the gradient
            self.batch_size = None
            self.learning_rate = learning_rate
            self.reg_lambda = reg_lambda
            self.loss_log = []
            self.threshold = threshold
            self.patience = patience
            self.epochs_no_improve = 0
            self.epoch = 0
            self.logger = logging.getLogger(logger)
            if not debug:
                self.logger.setLevel(logging.INFO)
            else:
                self.logger.setLevel(logging.DEBUG)
            self.model = {}
            super().__init__()
            
        def _gradient_step(self, dW2, db2, dW1, db1):
            # Applying gradient descent
            self.W2 -= (self.learning_rate * dW2 + self.reg_lambda * self.W2)
            self.b2 -= self.learning_rate * db2
            self.W1 -= (self.learning_rate * dW1 + self.reg_lambda * self.W1)
            self.b1 -= self.learning_rate * db1
            
        def yield_batch(self, X, Y):
            # Simple wrapper to convert X into batches/single examples to illustrate SGD vs batch vs gradient
            # - If self.batch_size = 1: SGD
            # - If self.batch_size \in ]1, X.shape[1][: batch
            # - If self.batch_size = X.shape[1] or is None, gradient
            batch_size = self.batch_size if self.batch_size is not None else X.shape[1]
            for ind in np.arange(0, np.ceil(X.shape[1] / batch_size), dtype=int):
                # Computing batch indices
                sel = np.arange(ind*batch_size, np.min([(ind+1)*batch_size, X.shape[1]]))
                # Yield batch from X 
                yield X[:, sel], Y[:, sel]
            
        def fit(self, X, Y):
            # Reset log of loss
            self.loss_log = [np.inf]
            
            for epoch in np.arange(self.n_epochs):
                self.epoch = epoch
                # Iterating for a number of epochs (see every examples in the training set X)
                
                for X_batch, Y_batch in self.yield_batch(X, Y):
                    # Iterating over batches to show SGD vs batch vs gradient
                    self.logger.debug("Xb %s\nYb %s\n" % (repr(X_batch.shape), repr(Y_batch.shape)))
                    
                    # Compute the gradients for the whole batch
                    dW2, db2, dW1, db1 = self.back_prop(X_batch, Y_batch)
                    # We update the parameters after each batch
                    self._gradient_step(dW2, db2, dW1, db1)
                    
                # We compute the loss after seeing every examples
                self.loss_log.append(self.loss(X, Y))
                
                if self._monitor_training():
                    # No improvement, quit
                    self.logger.info("\nNo improvement in loss, stopping\n")
                    # Set parameters to best values found
                    self.W1 = self.model["W1"]
                    self.b1 = self.model["b1"]
                    self.W2 = self.model["W2"]
                    self.b2 = self.model["b2"]
                    break
            return
        
        def predict_proba(self, X):
            return self.forward_pass(X)
        
        def predict(self, X):
            return self.predict_proba(X) >= self.threshold
                
        def _monitor_training(self):
            self.logger.info("\tepoch = %d\tloss = %f\n" % (self.epoch, self.loss_log[-1]))
            # Check for improvement
            if self.loss_log[-1] >= self.loss_log[-2]:
                self.epochs_no_improve += 1
            else:
                # Improved, reset counter
                self.epochs_no_improve = 0
                self.model["W1"] = self.W1
                self.model["b1"] = self.b1
                self.model["W2"] = self.W2
                self.model["b2"] = self.b2
            if self.epochs_no_improve >= self.patience / 3:
                # Seems like we're stuck, might want to decrease the learning rate a bit
                self.logger.info("Decreasing the learning rate by 0.5\n")
                self.learning_rate *= 0.5
            return True if self.epochs_no_improve > self.patience else False
        
        # Abstract methods that have to be implemented
        @abstractmethod
        def forward_pass(X):
            pass
        
        @abstractmethod
        def back_prop(Y, X):
            pass
        
        @abstractmethod
        def loss(X, Y):
            pass

.. code:: ipython3

    class ForFullyConnected(NeuralNetBase):
        
        # We define the activation functions, note that it'll be slightly different for the other implementation
        @staticmethod
        def _relu(x):
            return np.max((x, np.zeros_like(x)), axis=0)
    
        @staticmethod
        def _softmax(x):
            return np.exp(x) / np.exp(x).sum()
        
        # We need additional wrappers because we're processing a single example at a time
        
        def _forward_pass_single(self, x):
            # Recall that x is a vector in this first implementation
            self.logger.debug("%s Forward pass %s\n" % ("-"*5, "-"*5))
            self.logger.debug("x %s\n" % repr(x.shape))
            z1 = np.matmul(self.W1.T, x) + self.b1
            self.logger.debug("z1 %s\n" % repr(z1.shape))
            self.ind_z1 = (z1 >= 0).astype(np.uint8)
            self.h1 = ForFullyConnected._relu(z1)
            self.logger.debug("h1 %s\n" % repr(self.h1.shape))
            z2 = np.matmul(self.W2.T, self.h1) + self.b2
            self.logger.debug("z2 %s\n" % repr(z2.shape))
            h2 = ForFullyConnected._softmax(z2)
            self.logger.debug("h2 %s\n" % repr(h2.shape))
            return h2
        
        def forward_pass(self, X):
            # X is a matrix, call _forward_pass_single on each example
            return np.concatenate([clf_for._forward_pass_single(x.reshape(-1, 1)) for x in X.T], axis=1)
        
        def _loss_single(self, y, y_hat):
            # Recall y and y_hat are vectors
            # Either reshape W as vector and dot, or element wise mult or np.square
            penalty = self.reg_lambda/2 * (np.square(self.W1).sum() + np.square(self.W2).sum())
            loss = -y.T.dot(np.log(y_hat))
            return loss + penalty
        
        def loss(self, X, Y):
            # X and Y are matrices, we compute the loss over all examples
            return np.array([self._loss_single(y.reshape(-1, 1),
                                        self._forward_pass_single(x.reshape(-1, 1)))
                             for x, y in zip(X.T, Y.T)]).mean()
            
        def _back_prop_single(self, x, y):
            # Shouldn't be used outisde of .back_prop method!
            self.logger.debug("%s Backprop %s\n" % ("-"*5, "-"*5))
            y_hat = self._forward_pass_single(x)
            self.logger.debug("y %s\ny_hat %s\n" % (repr(y.shape), repr(y_hat.shape)))
            db2 = y_hat - y
            self.logger.debug("db2 %s\n" % repr(db2.shape))
            dW2 = np.matmul(self.h1, db2.T)
            self.logger.debug("h1 %s\ndW2 %s\n" % (repr(self.h1.shape), repr(dW2.shape)))
            db1 = self.ind_z1 * np.matmul(self.W2, db2)
            self.logger.debug("ind_z1 %s\ndb1 %s\n" % (repr(self.ind_z1.shape), repr(db1.shape)))
            dW1 = np.matmul(x, db1.T)
            self.logger.debug("x %s\ndW1 %s\n" % (repr(x.shape), repr(dW1.shape)))
            return dW2, db2, dW1, db1
        
        def back_prop(self, X, Y):
            dW2, db2, dW1, db1 = [], [], [], []
            self.logger.debug("Xb %s\nYb %s\n" % (repr(X.shape), repr(Y.shape)))
            for x, y in zip(X.T, Y.T):
                # This implementation isn't vectorized, loop on each example in the batch
                x = x.reshape(-1, 1)
                y = y.reshape(-1, 1)
                
                # Compute gradient updates
                _dW2, _db2, _dW1, _db1 = self._back_prop_single(x, y)
                dW2.append(_dW2)
                db2.append(_db2)
                dW1.append(_dW1)
                db1.append(_db1)
    
            # Average gradients over batch
            dW2 = np.array(dW2).mean(axis=0)
            db2 = np.array(db2).mean(axis=0)
            dW1 = np.array(dW1).mean(axis=0)
            db1 = np.array(db1).mean(axis=0)
            return dW2, db2, dW1, db1

Testing on fake data
--------------------

.. code:: ipython3

    X = np.random.rand(3, int(1e4))

It’s usually better to rescale the data before feeding it to neural
nets.

.. code:: ipython3

    X = (X - X.mean()) / X.std()

We create a simple classification problem where

.. math::


       y = \begin{cases} 
               1, & \quad \mathrm{if} \ \ x_1\mathrm{cos}(\pi x_2) \ \geq \ 0.01 \\
               0, & \quad \mathrm{otherwise.}
           \end{cases}

.. code:: ipython3

    Y = ((X[0, :] * np.cos(X[1, :]*np.pi)) >= 0.01)
    Y = np.vstack([Y, ~ Y]).astype(np.uint8)

Making sure classes are balanced

.. code:: ipython3

    print(Y[0, :].sum() / Y.shape[1])


.. parsed-literal::

    0.488


.. code:: ipython3

    print(X.shape, Y.shape)


.. parsed-literal::

    (3, 10000) (2, 10000)


Training. To make sure that we obtain the same results, we will force
the same seed in both implementations.

.. code:: ipython3

    clf = ForFullyConnected(X.shape[0], Y.shape[0], n_units=10, learning_rate=0.5, n_epochs=1e02, 
                            batch_size=None, debug=False, fix_seed=True)

.. code:: ipython3

    clf.logger.addHandler(logging.StreamHandler())

Lets see how long it takes to run 100 epochs on my Intel i7 laptop.

.. code:: ipython3

    %%time
    clf.fit(X, Y)


.. parsed-literal::

    	epoch = 0	loss = 0.690975
    
    	epoch = 1	loss = 0.690243
    
    	epoch = 2	loss = 0.689614
    
    ...
    
    	epoch = 98	loss = 0.660527
    
    	epoch = 99	loss = 0.660204
    


.. parsed-literal::

    CPU times: user 2min 52s, sys: 805 ms, total: 2min 53s
    Wall time: 2min 53s


Speeding up computations with linear algebra
--------------------------------------------

As I mentioned previously, neural nets can be implemented much more
efficiently by leveraging linear algebra. Here’s how.

Our previous implementation has to process each example individually.
However, for each example of the same batch, the parameters of the
network are the same and thus every computation carried on them is
identical (but :math:`x` is different). One can recognize that if we
instead process :math:`X` and :math:`Y` as matrices (or more generally
**tensors**), we can compute the forward pass, the loss and the gradient
for all examples of a given batch **at once**. The following simple
examples highlights how the sum of scalar products with generic vectors
:math:`x_1, x_2, x_3, y \in \mathbb{R}^p` in equivalent to summing a
single vector after a matrix product:

.. math::


   x_1^\intercal y + x_2^\intercal y + x_3^\intercal y \Longleftrightarrow \sum\begin{bmatrix} x_1 & x_2 & x_3\end{bmatrix}^\intercal y.

This means that we’ll be able to save **tons** of time by removing the
for loop on all the examples of a given batch.

Recall that we have :math:`X \in \mathbb{R}^{M\times N}` and
:math:`Y \in \mathbb{R}^{K\times N}`. Lets see what happens with the
forward pass if we simply substitute :math:`x` and :math:`y` for their
matrix counterparts:

.. math::


   \begin{aligned}
       Z^{(1)} = W^{(1)\intercal} X + b^{(1)}, & \quad \text{ where } W^{(1)} \in \mathbb{R}^{M\times p}, \ b^{(1)} \in \mathbb{R}^{p} \text{ and thus } Z^{(1)} \in \mathbb{R}^{p\times N} \\
       H^{(1)} = \mathrm{relu}(Z^{(1)}), & \quad \text{ where relu is applied element-wise, hence } H^{(1)} \in \mathbb{R}^{p\times n} \\ 
       Z^{(2)} = W^{(2)\intercal} H^{(1)} + b^{(2)}, & \quad \text{ where } W^{(2)} \in \mathbb{R}^{p\times K}, \ b^{(2)} \in \mathbb{R}^{K} \text{ and thus } Z^{(2)} \in \mathbb{R}^{K\times N} \\ 
       \hat{Y} = H^{(2)} = \mathrm{softmax}(Z^{(2)}), & \quad \text{ where softmax is applied element-wise on columns, hence } \hat{Y} \in \mathbb{R}^{K\times N} \\
   \end{aligned}

The only differences are that the bias term additions have to be
**broadcasted** to the columns of the :math:`W^\intercal H` products and
that the softmax function has to be tweaked to ensure we’re normalizing
(computing the denominator) over a single column of :math:`Z`. The loss
has to be changed such that we average on all examples too:

.. math::


   \mathcal{L}(Y, \hat{Y}) = -\frac{1}{N}\sum_n^N\sum_k^K \Big[Y \odot \log(\hat{Y})\Big]_{nk}

where the sums act on columns and rows respectively, i.e. summing on
classes first then examples.

Let’s now revisit the gradients we derived previsously, starting with
:math:`\nabla_{b^{(2)}}\mathcal{L}`:

.. math::


       \nabla_{b^{(2)}}\mathcal{L} = \frac{1}{N}\sum_n^N \Big[H^{(2)} - Y\Big]_{:,n}

where the subscript :math:`_{:,n}` denotes the :math:`n^\text{th}`
column vector of the matrix (:math:`n^\text{th}` example). Since
:math:`H^{(2)}, Y \in \mathbb{R}^{K\times N}`, we merely have to apply
the mean on the examples axis to yield the correct :math:`\mathbb{R}^K`
vector.

For :math:`\nabla_{W^{(2)}}\mathcal{L}`, we have:

.. math::


       \nabla_{W^{(2)}}\mathcal{L} = \frac{1}{N} H^{(1)}(H^{(2)} - Y)^\intercal

with :math:`(H^{(2)} - Y)^\intercal \in \mathbb{R}^{N\times K}` and
:math:`H^{(1)} \in \mathbb{R}^{p\times N}`, we merely have to compute
the matrix product to obtain the correct :math:`\mathbb{R}^{p\times K}`
matrix. However, to account for averaging on :math:`N` examples, we have
to divide by :math:`N`.

For :math:`\nabla_{b^{(1)}}\mathcal{L}`, observe that:

.. math::


      \underbrace{(W^{(2)}(H^{(2)}-Y))}_{\mathbb{R}^{p\times N}}\odot \underbrace{1_{Z^{(1)}}}_{\mathbb{R}^{p\times N}}

such that the Hadamard product is in :math:`p\times N` and thus
averaging on the :math:`N` examples yield the :math:`\mathbb{R}^p`
vector:

.. math::


       \nabla_{b^{(1)}}\mathcal{L} = \frac{1}{N}\sum_n^N\Big[(W^{(2)}(H^{(2)}-Y))\odot1_{Z^{(1)}}\Big]_{:, n}

Finally, for :math:`\nabla_{W^{(1)}}\mathcal{L}`, first observe that we
are multiplying :math:`X` by the transpose of the previous Hadamard
product, which yields:

.. math::


      \underbrace{X}_{\mathbb{R}^{m\times N}}\underbrace{\Big((W^{(2)}(H^{(2)}-Y))\odot1_{Z^{(1)}}\Big)^\intercal}_{\mathbb{R}^{N\times p}}

once again, the matrix product does all the work for us and we merely
have to divide by :math:`N` to account for the average on :math:`N`
examples:

.. math::


      \nabla_{W^{(1)}}\mathcal{L} = \frac{1}{N} X\Big((W^{(2)}(H^{(2)}-Y))\odot1_{Z^{(1)}}\Big)^\intercal

… and we’re done! We now have everything we need to upgrade our
implementation to a fully vectorized one!

Implementation
~~~~~~~~~~~~~~

.. code:: ipython3

    class FullyConnected(NeuralNetBase):
        
        # As noted previously, we have to specify the axis to make sure the computations are carried out correctly
        @staticmethod
        def _relu(X):
            return np.max((X, np.zeros_like(X)), axis=0)
        
        @staticmethod
        def _softmax(X):
            return np.exp(X) / np.exp(X).sum(axis=0)
            
        def forward_pass(self, X):
            # Recall that x is a vector in this first implementation
            self.logger.debug("%s Forward pass %s\n" % ("-"*5, "-"*5))
            self.logger.debug("X %s\n" % repr(X.shape))
            Z1 = np.matmul(self.W1.T, X) + self.b1
            self.logger.debug("Z1 %s\n" % repr(Z1.shape))
            self.ind_Z1 = (Z1 >= 0).astype(np.uint8)
            self.H1 = FullyConnected._relu(Z1)
            self.logger.debug("H1 %s\n" % repr(self.H1.shape))
            Z2 = np.matmul(self.W2.T, self.H1) + self.b2
            self.logger.debug("Z2 %s\n" % repr(Z2.shape))
            H2 = FullyConnected._softmax(Z2)
            self.logger.debug("H2 %s\n" % repr(H2.shape))
            return H2
        
        def loss(self, X, Y):
            # Recall Y and X are matrices
            Y_hat = self.forward_pass(X)
            # Either reshape W as vector and dot, or element wise mult or np.square
            penalty = self.reg_lambda/2 * (np.square(self.W1).sum() + np.square(self.W2).sum())
            loss = -((Y * np.log(Y_hat)).sum(axis=0).mean())
            return loss + penalty
        
        def back_prop(self, X, Y):
            self.logger.debug("%s Backprop %s\n" % ("-"*5, "-"*5))
            Y_hat = self.forward_pass(X)
            self.logger.debug("Y %s\nY_hat %s\n" % (repr(Y.shape), repr(Y_hat.shape)))
            N = Y.shape[1]
            # We're averaging to compute db1, so we need to store intermediate result
            temp = (Y_hat - Y)
            db2 = temp.mean(axis=1, keepdims=True)
            self.logger.debug("db2 %s\n" % repr(db2.shape))
            dW2 = 1/N * np.matmul(self.H1, temp.T)
            self.logger.debug("H1 %s\ndW2 %s\n" % (repr(self.H1.shape), repr(dW2.shape)))
            temp = (self.ind_Z1 * np.matmul(self.W2, temp))
            db1 = temp.mean(axis=1, keepdims=True)
            self.logger.debug("ind_Z1 %s\ndb1 %s\n" % (repr(self.ind_Z1.shape), repr(db1.shape)))
            dW1 = 1/N * np.matmul(X, temp.T)
            self.logger.debug("x %s\ndW1 %s\n" % (repr(X.shape), repr(dW1.shape)))
            return dW2, db2, dW1, db1

Training

.. code:: ipython3

    clf = FullyConnected(X.shape[0], Y.shape[0], n_units=10, learning_rate=0.5, n_epochs=1e02, 
                         batch_size=None, debug=False, fix_seed=True)

We can now compare our two implementations and hopefully see a speed up!
Running for 100 epochs once again.

.. code:: ipython3

    %%time
    clf.fit(X, Y)


.. parsed-literal::

    	epoch = 0	loss = 0.690975
    
    	epoch = 1	loss = 0.690243
    
    	epoch = 2	loss = 0.689614
    
    ...
    
    	epoch = 98	loss = 0.660527
    
    	epoch = 99	loss = 0.660204
    


.. parsed-literal::

    CPU times: user 1.99 s, sys: 100 ms, total: 2.09 s
    Wall time: 1.11 s


It is more than 2 orders of magnitude faster!

Notes on debugging
------------------

Given our very simple API and the fact that both our implementation
share the same general structure, it is quite easy to do a couple test
to make sure our implementations are consistent.

.. code:: ipython3

    clf_for = ForFullyConnected(X.shape[0], Y.shape[0], n_units=2, learning_rate=0.5, n_epochs=2, debug=False, 
                                fix_seed=True)

.. code:: ipython3

    clf = FullyConnected(X.shape[0], Y.shape[0], n_units=2, learning_rate=0.5, n_epochs=2, debug=False,
                         fix_seed=True)

.. code:: ipython3

    clf.logger.addHandler(logging.StreamHandler())

Making sure the weights are the same

.. code:: ipython3

    all([(clf.W2 == clf_for.W2).all(),
         (clf.b2 == clf_for.b2).all(),
         (clf.W1 == clf_for.W1).all(),
         (clf.b1 == clf_for.b1).all()])




.. parsed-literal::

    True



Comparing the forward passes. Since there might be numerical
instabilities (of the order of magnitude of eps), we use np.allclose to
do comparisons.

.. code:: ipython3

    np.allclose(clf_for.forward_pass(X), clf.forward_pass(X), atol=1e-15, rtol=1e-15)




.. parsed-literal::

    True



Comparing the losses

.. code:: ipython3

    np.allclose(clf_for.loss(X, Y), clf.loss(X, Y), atol=1e-15, rtol=1e-15)




.. parsed-literal::

    True



Comparing the back props

.. code:: ipython3

    for bp1, bp2 in zip(clf_for.back_prop(X, Y), clf.back_prop(X, Y)):
        print(np.allclose(bp1, bp2, atol=1e-15, rtol=1e-15))


.. parsed-literal::

    True
    True
    True
    True

