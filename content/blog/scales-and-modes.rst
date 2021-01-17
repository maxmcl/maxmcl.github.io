Notes on scales, modes and chords
#################################
:date: 2020-12-31
:cover: {static}/static/music.jpg
:summary: Things I learned about music scales and their modes
:tags: music theory
:hide_summary: True
:TODO: links in post

I recently started learning more about music theory and decided to create this
page as a reference for myself. It discusses how modes are related to the
major scale and how the chords that are within a given mode can be found.

I didn't find any ressource that put all of this information together, so I
decided to make one.

.. contents::

\

Major scale, or the ionian mode
===============================
The major scale is the most commonly used scale in the western music. It is
made of 7 out of the 12 notes in modern music. The notes in the scale can be
obtained for any key (note) by applying the following pattern from a given 
*root note*.

.. block-info:: The major scale pattern

    ::

        W - W  - H - W - W  - W  - H

    Here *W* denotes a *whole step*, or two *intervals/semitones*, whereas *H*
    denotes a *half step*, or one *interval/semitone*. A whole step is two half
    steps.

    ::

        Pattern:         W - W  - H - W - W  - W  - H
        Intervals:   0 - 2 - 4  - 5 - 7 - 9  - 11 - 12
        Key of A:    A - B - C# - D - E - F# - G# - A

The major scale has 7 so-called *modes*, which are simply translations of the
previous pattern if you imagine that it loops back after the *octave*. More on
that later when we look at the phrygian scale.

The ionian mode is the *not* permuted (or *0*-permuted) major scale and can be 
expressed as the following:

Note that what I call *intervals*, some people might call *semitones*.
I also do not know enough about when a note should be *flat* (b) or *sharp* 
(#), so I will leave every note as # to make it easier to follow.

Triads
---------
Chords are often called *triads* because they are made up from *three* notes
from the scale. Note that some chords (like *sevent chords*) might contain
more than 3 notes. 

.. block-info:: Creating a triad

    Rule to compose a triad (chord): positions 0 - 3 - 5 from the 
    intervals/notes in the scale, starting from a given root.

    There are 7 notes in the scale (excluding the octave) which means 7
    possible chords.

    To get a 7th chord, you simply need to add the position 7 from the scale
    (such that you have positions 0-3-5-7) to the chord. More on that later.

    Note that a *power chord* is simply made from the 0 and 5 positions and is 
    not technically a triad.

Examples for the major scale in the key of A:

::

-   Chord 1 (root = A):  0  - 4 - 7,  or A  - C# - E
-   Chord 3 (root = C#): 4  - 7 - 11, or C# - E  - G# 
-   Chord 7 (root = G#): 11 - 2 - 5,  or G# - B  - D

... so on for all other positions

.. block-info:: Types of chords

   It is important to consider that, while the positions in the scale are
   always fixed (0-3-5), the actual distance in intervals between the notes
   will vary. This is caused by the uneven/asymmetrical whole/half step
   pattern used to build the scale.

   This leads to 4 types of chords: major, minor, diminished chords and 
   augmented chords:

   :Major chord:
     comprises a major third (4 intervals above the root).

   :Minor chord:
       comprises a minor third (3 intervals above the root).

   :Diminished chord:
       comprises a minor third (3 intervals above the root) and a diminished 
       fifth (6 intervals above the root as opposed to the usual 7 for a perfect 
       fifth).

   :Augmented chord:
       TODO.

Let's analyze the previous chords: 

::

    -   Chord 1 (A - C# - E): C# is 4 intervals above the root, hence its a major
        chord (A major chord)
    -   Chord 3 (C# - E - G#): E is 3 intervals above the root, hence its a minor
        chord (C# minor chord)
    -   Chord 6 (G# - B - D): B is 3 intervals above the root and D is 6 intervals
        above the root, hence it's a diminished chord (G# diminished chord)


Phrygian dominant scale
=======================
Let's repeat the same example but for the phrygian scale (in fact this works
for any scale).

.. block-info:: The phrygian dominant scale

    ::

        H  - (HW) - H - W - H - W  - H

    * (HW) denotes a minor third, or 3 intervals

    ::

        Pattern:         H  - (HW) - H - W - H - W  - H
        Intervals:   0 - 1  - 4    - 5 - 7 - 8 - 10 - 12
        Key of A:    A - A# - C#   - D - E - F - G - A

A phrygian chords
-----------------
Again, looking at chords 1, 3 and 7 for the key of A in phrygian mode:
::

-   Chord 1 (root = A):  0  - 4 - 7,  or A  - C# - E
-   Chord 3 (root = C#): 4  - 7 - 11, or C# - E  - G 
-   Chord 7 (root = G):  10 - 0 - 2,  or G  - A# - D

and we can analyze the chords like before:
::

    -   Chord 1: identical to major mode (A major)
    -   Chord 3: E and G are respectively 3 and 6 intervals above the root, 
        hence chord 3 is C# diminished
    -   Chord 7: A# is 3 intervals above G and D is 7 intervals above G,
        hence chord 7 is A# minor

C phrygian chords
-----------------
Here is another example in the key of C, this time also including 7th chords.

::

    Pattern:         H  - (HW) - H - W - H  - W  - H
    Intervals:   0 - 1  - 4    - 5 - 7 - 8  - 10 - 12
    Key of C:    C - C# - E    - F - G - G# - A# - C 

Plain chords can be obtained by removing the last note:
::

    1.  C maj 7     -> C  E  G  A#
    2.  C# maj 7    -> C# F  G# C
    3.  E dim 7     -> E  G  A# C#
    4.  F min 7     -> F  G# C  E
    5.  G dim 7     -> G  A# C# F
    6.  G# aug 7    -> G# C  E  G
    7.  A# min 7     -> A# C# F  G#
