Backends
========

Contracts
---------

Subclass one of these to write a plugin; see :doc:`/plugins`.

.. automodule:: anyshipping.backends.base
   :members:
   :show-inheritance:

.. automodule:: anyshipping.tracking.base
   :members:
   :show-inheritance:

Built-in shipping backends
--------------------------

Each backend's ``Settings`` class lists the ``OPTIONS`` keys it accepts.

.. automodule:: anyshipping.backends.fake
   :members:
   :show-inheritance:

.. automodule:: anyshipping.backends.easypost
   :members:
   :show-inheritance:

.. automodule:: anyshipping.backends.shippo
   :members:
   :show-inheritance:

Built-in tracking backends
--------------------------

.. automodule:: anyshipping.tracking.fake
   :members:
   :show-inheritance:

.. automodule:: anyshipping.tracking.ship24
   :members:
   :show-inheritance:
