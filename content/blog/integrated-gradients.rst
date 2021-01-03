Integrated gradients — A Numpy implementation
=============================================
:date: 2020-03-10
:cover: {static}/static/integrated-gradients_files/cover.png
:summary: A Numpy implementation of the integrated gradients algorithm 
:tags: machine learning
:hide_summary: True

Implementing the algorithm and trying to get an intuition of why/how it
works.

`Contents`_
-----------

-   `References`_
-   `Toy example`_
-   `Integrated gradients`_
-   `Implementation`_

`References`_
-------------

-  `The original paper <https://arxiv.org/pdf/1703.01365.pdf>`__
-  `Previous work on path
   methods <https://link.springer.com/article/10.1007/s001820400173>`__
-  `An investigation on the baseline
   choice <https://distill.pub/2020/attribution-baselines/>`__

`Toy example`_
--------------

Lets build a simple model to play around with the integrated gradients
algorithm. Skip to the next section for a discussion on integrated
gradients.

The class below represents a **trained** binary logistic regression
classifier.

.. code:: ipython3

    import numpy as np
    import matplotlib.pyplot as plt
    
    %matplotlib inline

    plt.rcParams.update(
        {
            'axes.labelcolor': 'white',
            'axes.edgecolor': 'white',
            'xtick.color': 'white',
            'ytick.color': 'white',
            'text.color': 'white',
        }
    )

.. code:: ipython3

    class Logistic:
        """
        Class that represents a trained binary logistic regression model
        :params w: (np.array) weights of the model. Must match the number of 
                   features
        :params b: (scalar) bias of the model
        """
        def __init__(self, w, b):
            self.w = w
            self.b = b
            
        def fobj(self, X):
            """
            Computes the sigmoid function at X 
            (process multiple inputs at once)
            .. math::
                f(X) : \mathbb{R}^{m,n} \to \mathbb{R}^m = 
                \frac{1}{1 + \exp(-Xw - b)}
            """
            return 1 / (1 + np.exp(-np.matmul(X, self.w) - self.b))
        
        def gobj(self, X):
            """
            Computes the gradient of the sigmoid function at X
            .. math::
                \nabla f(X) : \mathbb{R}^{m,n} \to \mathbb{R}^{m,n} =
                (1 - f(X)) \odot f(X) \odot w^t
            
            where $\odot$ denotes the Hadamard (element-wise) product
            """
            f = self.fobj(X)
            return ((1 - f) * f)[:, None] * self.w
        

Lets define some arbitrary weights and bias for the sake of this
example. In a real world scenario, this would be a trained model.

.. code:: ipython3

    model = Logistic(np.array([10.0, -1.0]), -0.05)

Reference and baseline input (required by the algorithm, 
`more on that here <#integrated-gradients>`_)

.. code:: ipython3

    x_t, x_b = np.array([[0.5, -0.5]]), np.zeros((1, 2))
    x_t, x_b




.. parsed-literal::

    (array([[ 0.5, -0.5]]), array([[0., 0.]]))



Given a threshold of 0.5 on the output probability, the model classifies 
:math:`x_b` as class 0 and :math:`x_t` as class 1:

.. code:: ipython3

    model.fobj(x_b), model.fobj(x_t)




.. parsed-literal::

    (array([0.4875026]), array([0.99572207]))



.. code:: ipython3

    model.gobj(x_b), model.gobj(x_t)




.. parsed-literal::

    (array([[ 2.49843815, -0.24984382]]), array([[ 0.04259625, -0.00425962]]))



Validating that passing multiple inputs at once works

.. code:: ipython3

    X_b, X_t = x_b.repeat(5, axis=0), x_t.repeat(5, axis=0)
    model.fobj(X_b), model.fobj(X_t)




.. parsed-literal::

    (array([0.4875026, 0.4875026, 0.4875026, 0.4875026, 0.4875026]),
     array([0.99572207, 0.99572207, 0.99572207, 0.99572207, 0.99572207]))



.. code:: ipython3

    model.gobj(X_b), model.gobj(X_t)




.. parsed-literal::

    (array([[ 2.49843815, -0.24984382],
            [ 2.49843815, -0.24984382],
            [ 2.49843815, -0.24984382],
            [ 2.49843815, -0.24984382],
            [ 2.49843815, -0.24984382]]),
     array([[ 0.04259625, -0.00425962],
            [ 0.04259625, -0.00425962],
            [ 0.04259625, -0.00425962],
            [ 0.04259625, -0.00425962],
            [ 0.04259625, -0.00425962]]))



`Integrated gradients`_
-----------------------

Integrated gradients (I)G is a specialized class of so-called *path methods*,
which stem from game theory (see Friedman 2004). The authors claim that path 
methods are the only type of methods that satisfy a set of axioms, which they 
argue are crucial for interpretation techniques. For more details, please read
the original paper. The general formula of integrated gradients on a
path :math:`\gamma(\alpha) : \mathbb{R} \to \mathbb{R}^n` is stated as
follows:

.. math::  IG(x)_i = \int_0^1 \frac{\partial f(\gamma(\alpha))}{\partial \gamma(\alpha)_i}\frac{\partial\gamma(\alpha)_i}{\partial\alpha} d\alpha 

where :math:`i` denotes the :math:`i^\text{th}` input feature
:math:`x_i \in \mathbb{R}` of a trained model
:math:`f(x; \theta): \mathbb{R}^n \to [0, 1]`, where :math:`\theta` are
trained parameters (omitted from now on). Also note that the derivative
of :math:`f` in the integral is with respect to :math:`x`.
:math:`\gamma(\alpha)` is simply an :math:`x` value that will be taken
along the trajectory.

IG is the specific case of path method where :math:`\gamma(\alpha)` is
the linear trajectory

.. math::  \gamma(\alpha) = x_b + \alpha \cdot (x_t - x_b) 

where :math:`x_b \in \mathbb{R}^n`, a baseline input, and
:math:`x_t \mathbb{R}^n`, the target input for which we want attribution
scores. Note that :math:`\gamma(0) = x_b` and :math:`\gamma(1) = x_t`:
all the others values are interpolated along the straight line between
:math:`x_b` and :math:`x_t`. This baseline is an artifact of this method
and is used to represent the absence of a/all the features in such a way
that the :math:`\mathrm{IG}` attributions can be entierely affected to
the target.

By substituion, we obtain the attribution score for :math:`x_i`:

.. math::  \mathrm{IG}(x_t)_i = (x_t - x_b)_i \cdot \int_0^1 \frac{\partial f(x_b + \alpha(x_t - x_b))}{\partial x_i} d\alpha 

Lets look at this equation piece by piece.

Breaking down the equation
~~~~~~~~~~~~~~~~~~~~~~~~~~

Without knowing much about path methods, we can recognize that IG is a
form of `line
integral <http://tutorial.math.lamar.edu/Classes/CalcIII/LineIntegralsVectorFields.aspx>`__.
First, note that the gradient of the model
:math:`\nabla f(x) : \mathbb{R}^n \to \mathbb{R}^n` is a vector field:
for each input vector :math:`x`, we have an output vector of the
derivative with respect to each feature :math:`x_i`.

The integral of any vector field :math:`F(x)` along a curve :math:`C`
can be parametrized by a scalar :math:`\alpha` such that we can obtain:

.. math::  \int_C F(x) \cdot dx =  \int_0^1 F(\gamma(\alpha))^T \frac{\partial \gamma(\alpha)}{\partial \alpha} d\alpha 

where :math:`\gamma \in \mathbb{R}^n` and :math:`\alpha \in \mathbb{R}`
and :math:`^T` denotes a transpose operation (dot product).

If we set

.. math:: F(x) = \nabla f(x)_i : \mathbb{R}^n \to \mathbb{R}

that is, we only take the derivative of our model at :math:`x` with
respect to :math:`x_i`, than only the :math:`i^\text{th}` component of
the dot product will be non null. We also note that for the linear
trajectory :math:`\gamma(\alpha)` defined above, we have

.. math::  \frac{\partial \gamma(\alpha)}{\partial \alpha} = x_t - x_b \in \mathbb{R}^n 

By plugging back into the integral, you should exactly get the
:math:`\mathrm{IG}_i`. integral.

Finally, we can come full circle by citing the `fundamental theorem of
line
integrals <http://tutorial.math.lamar.edu/Classes/CalcIII/FundThmLineIntegrals.aspx>`__

.. math::  \int_C \nabla f \cdot dx = f(x_t) - f(x_b) 

where :math:`C` is the trajectory parametrized by
:math:`\gamma(\alpha)`. Looking back at :math:`\mathrm{IG}_i`, we can
identify that

.. math::  \sum_i \mathrm{IG}(x_t)_i = \int_C \nabla f \cdot dx = f(x_t) - f(x_b) 

This is great because we now have a way to validate that our
implementation works.

A bit of intuition
~~~~~~~~~~~~~~~~~~

Drawing the parallel with line integrals allows us to better understand
what the integrated gradients method is doing.

In a nutshell, it tries to measure which part of :math:`f(x_t) - f(x_b)`
is **only caused by :math:`x_i`**. We can interpret the integral as the
cumulative variation produced in the output of the model **only** by the
feature :math:`x_i` if we were to move from :math:`x_b` to :math:`x_t`.

In physics, line integrals are used to compute the *work* , for instance
if you want to lift a crate subject to a gravitional (vector) field.

You might wonder why we are not simply looking at the gradients at the
endpoints of the trajectory.

This highlights the importance of the baseline, which is used in IG to
represent the absence of a/all features.

`Implementation`_
-----------------

Noting that: 

1.  The derivatives should be evaluated on all features at once, but the 
    integrals should be computed on each individual features independently 
2.  By making use of vectorized operations, we can directly compute the 
    :math:`\mathrm{IG} \in \mathbb{R}^n` vector at once rather 
    than by component. 

First, note the Jacobian matrix

:math:`J(X) : \mathbb{R}^{m,n} \to \mathbb{R}^{m,n}`

.. math::  J(X) = \begin{bmatrix} \nabla f(x^{(1)}) \\ \nabla f(x^{(2)}) \\ \vdots \\ \nabla f(x^{(m)}) \end{bmatrix} 

where :math:`X` is a matrix of :math:`m` :math:`x` observations
(e.g. interpolated values along the trajectory). Then we can write

.. math::  \mathrm{IG}(x_t) = (x_t - x_b) \odot \text{int}(J(X_\alpha))

where $\odot$ is the Hadamard (element-wise) product, $X_\alpha$ is the matrix
of $m$ interpolated values and $\text{int}()$ is a numerical approximation of 
the integral (e.g. np.trapz) along the examples/first dimension such that the 
output of $\text{int}() \in \mathbb{R}^n$.

We can make a fairly efficient implementation.

.. code:: ipython3

    def ig(model, x_t, x_b, n_steps=300):
        """
        Integrated gradients algorithm
        .. math::
            \mathrm{IG}_i = (x_t - x_b)_i \cdot \int_0^1
            \frac{\delta f(x_b + \alpha(x_t - x_b))}{\delta x_i} d\alpha
        The IG score of the ith feature is the integral of the partial 
        derivative of f with respect to the ith feature on a straight line 
        between the baseline and the target (parametrized by alpha).
            
        :param gobj: (function) function that computes the gradient for 
        multiple inputs (m, n)
        :param x_t: (np.array) reference input
        :param x_b: (np.array) baseline input
        :param n_steps: (int) number of interpolation steps to use
        :return: (np.array) x_t integrated gradients attributions
        """
        n_steps = int(n_steps) if not isinstance(n_steps, int) else n_steps
        delta = x_t - x_b  # (1, n)
        steps = np.linspace(0, 1, n_steps)[:, None]  # (n_steps, 1)
        # Create a matrix of interpolated inputs
        X_i = x_b + steps * delta  # (n_steps, n)
        # Get the gradients for all features for each inputs
        grads = model.gobj(X_i)  # (n_steps, n)
        # Integrate along the inputs dimension for each feature
        int_grad = np.trapz(grads, steps, axis=0)  # (1, n)
        ig = delta * int_grad  # (1, n)
        # I will return the gradients and the steps to display other stuff
        return ig, grads, steps


Testing & analyzing our toy example
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The algorithm correctly uncovers that :math:`x_1` is more important
because :math:`w_1` has a bigger magnitude

.. code:: ipython3

    attrib, grads, steps = ig(model, x_t, x_b, 1e3)
    attrib


.. parsed-literal::

    array([[0.46201768, 0.04620177]])



As mentioned previously, the sum of the attribution scores should be
equal to the difference between the model outputs.

.. code:: ipython3

    attrib.sum(), (model.fobj(x_t) - model.fobj(x_b))[0]




.. parsed-literal::

    (0.5082194446236203, 0.5082194710645056)



To get a better understanding of what is going on, we will plot both the
objective function and its gradient in the space of :math:`x` and look at
the IG trajectory between :math:`x_b` and :math:`x_t`.

Lets define a grid of :math:`x` values:

.. code:: ipython3

    n_vals = 501
    vals = np.linspace(-0.6, 0.6, n_vals)
    x1, x2 = np.meshgrid(vals, vals)

Convert the mesh values into :math:`(m, n)` format for our model

.. code:: ipython3

    X = np.c_[x1.flatten(), x2.flatten()]
    X.shape




.. parsed-literal::

    (251001, 2)



Convert outputs to mesh size

.. code:: ipython3

    f, grad = model.fobj(X).reshape(x1.shape), model.gobj(X).reshape(*x1.shape, -1)
    f.shape, grad.shape




.. parsed-literal::

    ((501, 501), (501, 501, 2))


Contour plot of the objective function and the IG path between :math:`x_b` and
:math:`x_t`:

.. code:: ipython3

    fig, ax = plt.subplots(figsize=(9, 6))
    cmap = ax.contourf(x1, x2, f, levels=50)
    fig.colorbar(cmap)
    ax.plot(*np.r_[x_b, x_t].T, "k-d")
    ax.set_title("Model output values")
    ax.set_xlabel("$x_1$")
    ax.set_ylabel("$x_2$")
    plt.show()



.. image:: {static}/static/integrated-gradients_files/integrated-gradients_33_0.png


3D representation of the objective function and the IG path between :math:`x_b`
and :math:`x_t`:

.. code:: ipython3

    from mpl_toolkits.mplot3d import Axes3D
    from matplotlib import cm

.. code:: ipython3

    fig = plt.figure(figsize=(12, 7))
    ax = fig.gca(projection="3d")
    cmap = ax.plot_surface(
      x1, x2, f, antialiased=True, vmin=0, vmax=1,
      cmap=cm.viridis, zorder=0
    )
    fig.colorbar(cmap, shrink=0.5, aspect=5)
    ax.plot(
      *np.r_[x_b, x_t].T, model.fobj(np.r_[x_b, x_t]), "k-d", antialiased=True,
      zorder=10
    )
    ax.view_init(15, -135)
    ax.set_zlim(-0.25, 1.25)
    ax.set_title("Model output values")
    ax.set_xlabel("$x_1$")
    ax.set_ylabel("$x_2$")
    plt.tight_layout()
    plt.show()


.. image:: {static}/static/integrated-gradients_files/cover_small.png


Lets now compare the partial derivatives of the objective function with respect
to both :math:`x_1` and :math:`x_2` individually:


.. code:: ipython3

    grad_levels = np.linspace(grad.flatten().min(), grad.flatten().max(), 50)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 6))
    cmap = ax1.contourf(x1, x2, grad[:, :, 0], levels=grad_levels)
    fig.colorbar(cmap, ax=ax1)
    ax1.plot(*np.r_[x_b, x_t].T, "k-d")
    ax1.set_title("Gradient w.r.t. $x_1$")
    ax1.set_xlabel("$x_1$")
    ax1.set_ylabel("$x_2$")
    cmap = ax2.contourf(x1, x2, grad[:, :, 1], levels=grad_levels)
    fig.colorbar(cmap, ax=ax2)
    ax2.plot(*np.r_[x_b, x_t].T, "k-d")
    ax2.set_title("Gradient w.r.t. $x_2$")
    ax2.set_xlabel("$x_1$")
    ax2.set_ylabel("$x_2$")
    plt.show()



.. image:: {static}/static/integrated-gradients_files/integrated-gradients_36_0.png

From the previous plot, we can gather that most of the variation in :math:`f`
will be attributed to :math:`x_1`. This makes sense in this case because
:math:`w_1` has a much greater magnitude than :math:`w_2`, directly
multiplies :math:`x_1` and the sigmoid function is monotonic.


Overlay of the gradient vector field on the objective function contour plot:

.. code:: ipython3

    skip_size = 40
    xx1, xx2, xxgrad = (
        x1[::skip_size, ::skip_size],
        x2[::skip_size, ::skip_size],
        grad[::skip_size, ::skip_size]
    )

    fig, ax = plt.subplots(figsize=(9, 6))
    cmap = plt.contourf(x1, x2, f, levels=50)
    plt.quiver(xx1, xx2, xxgrad[:, :, 0], xxgrad[:, :, 1])
    fig.colorbar(cmap)
    ax.set_title("Gradient vector field")
    ax.set_xlabel("$x_1$")
    ax.set_ylabel("$x_2$")
    plt.show()



.. image:: {static}/static/integrated-gradients_files/integrated-gradients_38_0.png

This previous plot is more of the same.


Lets now do our own cumulative *trapz* to show the cumulative gradient
contribution. This should confirm what we observed previously.

.. math::  \int_a^b f(x) dx \approx (b - a) \cdot \frac{f(a) + f(b)}{2} 

.. code:: ipython3

    integral = (
        (x_t - x_b) *
        (
           (steps[1:, :] - steps[:-1, :]) *
           (grads[1:, :] + grads[:-1, :]) / 2
        ).cumsum(axis=0)
    )
    f, ax = plt.subplots()
    ax.plot(steps[1:], integral[:, 0])
    ax.plot(steps[1:], integral[:, 1])
    ax.set_title("Cumulative attribution for $x_1$ and $x_2$")
    ax.set_xlabel("alpha")
    ax.set_ylabel("Cumulative attribution")
    plt.show()



.. image:: {static}/static/integrated-gradients_files/integrated-gradients_40_0.png

And it does. The orange curve (attribution to :math:`x_2`) is dwarfed by the
attribution to :math:`x_1` (the blue curve).

Finally, lets stress that simply looking at the gradient at the endpoints of 
the trajectories is not enough to explain the feature importance:

.. code:: ipython3

    grads[0, :], grads[-1, :]




.. parsed-literal::

    (array([ 2.49843815, -0.24984382]), array([ 0.04259625, -0.00425962]))

while the gradient w.r.t :math:`x_1` has a much larger magnitude, both
variables seemed to have decreased by a factor of :math:`10^{3}`. An even
better example would be to consider a valley-shaped function and imagine that
both the baseline and the target are on both sides of the valley.
