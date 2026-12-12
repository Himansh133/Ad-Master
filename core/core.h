#pragma once
#include <cstdint>
#include <pybind11/pybind11.h>

namespace py = pybind11;
using Units = std::int64_t;
Units units(py::handle value);
void bind_metrics(py::module_ &m);
