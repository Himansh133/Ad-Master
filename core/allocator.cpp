#include "core.h"
#include <pybind11/stl.h>
#include <algorithm>
#include <cstdint>
#include <map>
#include <string>
#include <vector>


Units units(py::handle value) {
    if (PyLong_CheckExact(value.ptr())) {
        auto n = PyLong_AsLongLong(value.ptr());
        if (n >= 0) return n;
        if (PyErr_Occurred()) throw py::error_already_set();
    }
    throw py::value_error("Expected nonnegative whole units");
}

struct Block {
    py::object slope;
    std::string campaign;
    Units capacity;
};

auto allocate(py::object cap, py::object reserve, py::dict floors, py::dict segments) {
    const auto held = units(reserve);
    auto remaining = units(cap) - held;
    if (remaining < 0) throw py::value_error("Reserve exceeds cap");
    if (floors.size() != segments.size()) throw py::value_error("Campaign sets differ");

    auto decimal = py::module_::import("decimal").attr("Decimal");
    auto zero = decimal(0);
    std::map<std::string, Units> allocation;
    std::vector<Block> options;
    for (auto [key, minimum] : floors) {
        if (!PyUnicode_Check(key.ptr()) || !segments.contains(key))
            throw py::value_error("Expected matching string campaign IDs");
        auto name = key.cast<std::string>();
        auto floor = units(minimum);
        if (floor > remaining) throw py::value_error("Infeasible reserve and floors");
        remaining -= floor;
        allocation[name] = floor;
        auto previous = decimal("Infinity");
        for (auto item : segments[key]) {
            auto pair = py::tuple(py::reinterpret_borrow<py::object>(item));
            if (pair.size() != 2) throw py::value_error("Expected capacity and slope");
            auto capacity = units(pair[0]);
            py::object slope;
            try {
                slope = decimal(py::str(pair[1]));
            } catch (py::error_already_set &e) {
                if (!e.matches(PyExc_ArithmeticError)) throw;
                throw py::value_error("Invalid slope");
            }
            if (!slope.attr("is_finite")().cast<bool>() || slope < zero || slope > previous)
                throw py::value_error("Expected finite nonincreasing nonnegative slopes");
            previous = slope;
            if (capacity && slope > zero) options.push_back({slope, name, capacity});
        }
    }
    // Concavity guarantees that earlier blocks are at least as valuable.
    std::stable_sort(options.begin(), options.end(), [](const Block &a, const Block &b) {
        if (a.slope.equal(b.slope)) return a.campaign < b.campaign;
        return a.slope > b.slope;
    });
    for (const auto &block : options) {
        if (!remaining) break;
        auto added = std::min(remaining, block.capacity);
        allocation.at(block.campaign) += added;
        remaining -= added;
    }
    return py::make_tuple(allocation, remaining, held);
}

PYBIND11_MODULE(adyield_core, m) {
    bind_metrics(m);
    m.def("allocate", &allocate, py::arg("cap"), py::arg("reserve"),
          py::arg("floors"), py::arg("segments"));
}
