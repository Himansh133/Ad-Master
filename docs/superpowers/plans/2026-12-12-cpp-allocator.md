# Native budget allocation

- Compare adyield_core.allocate(cap, reserve, floors, segments) with the Section 11 Python example in core/tests/test_allocate.py. Check invalid budgets, ties, locks and unallocated funds.
- Build core/allocator.cpp as an in-process C++20 extension with pybind11, CMake and scikit-build-core. Keep fixed integer units and decimal ordering.
- Document the boundary and build in the blueprint. Install the wheel and run the parity and original audit tests.
