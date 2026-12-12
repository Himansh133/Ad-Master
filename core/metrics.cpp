#include "core.h"
#include <cmath>
#include <string>

namespace {
// Decimal strings keep fractions exact even when Python's Decimal context is small.
py::object number(py::object value) {
    auto decimal = py::module_::import("decimal").attr("Decimal");
    auto fraction = py::module_::import("fractions").attr("Fraction");
    auto text = py::str(value);
    if (py::len(text) > 64) throw py::value_error("Decimal input too long");
    py::object d;
    try {
        d = decimal(text);
    } catch (py::error_already_set &e) {
        if (!e.matches(PyExc_ArithmeticError)) throw;
        throw py::value_error("Invalid decimal");
    }
    if (!d.attr("is_finite")().cast<bool>() || d < py::int_(0) ||
        std::abs(d.attr("as_tuple")().attr("exponent").cast<double>()) > 64)
        throw py::value_error("Expected a finite nonnegative decimal with exponent within ±64");
    return fraction(d);
}

py::dict plan(py::object price, py::object margin, py::object months,
              py::object other, py::object trial) {
    auto p = units(price), cost = units(other);
    auto g = number(margin), t = number(months);
    if (!p || g > py::int_(1) || t.equal(py::int_(0)) || t > py::int_(120))
        throw py::value_error("Invalid price, margin or payback period");
    if (!trial.is_none()) {
        trial = number(trial);
        if (trial > py::int_(1)) throw py::value_error("Probability exceeds one");
    }
    auto ceiling = (g * t * py::int_(p) - py::int_(cost)).attr("__floor__")();
    py::dict out;
    out["trial_target_micros"] = py::none();
    out["reason"] = py::none();
    if (ceiling <= py::int_(0)) {
        out["paid_ceiling_micros"] = "0";
        out["reason"] = "no_positive_ad_allowance";
    } else {
        out["paid_ceiling_micros"] = py::str(ceiling);
        if (!trial.is_none())
            out["trial_target_micros"] = py::str((trial * ceiling).attr("__floor__")());
    }
    return out;
}

py::dict metrics(py::object spend, py::object clicks, py::object impressions,
                 py::object credit, py::object revenue) {
    units(spend);
    units(clicks);
    units(impressions);
    if (!revenue.is_none()) units(revenue);
    auto events = number(credit);
    auto fraction = py::module_::import("fractions").attr("Fraction");
    py::dict out, reasons;
    auto ratio = [&](const char *key, py::object a, py::object b, const char *reason) {
        if (a.is_none() || b.equal(py::int_(0))) {
            out[key] = py::none();
            reasons[key] = a.is_none() ? "missing_revenue" : reason;
        } else {
            out[key] = fraction(a, b);
        }
    };
    ratio("ctr", clicks, impressions, "no_impressions");
    ratio("cpc_micros", spend, clicks, "no_clicks");
    ratio("cvr", events, clicks, "no_clicks");
    ratio("cpa_micros", spend, events, "no_credit");
    ratio("roas", revenue, spend, "no_spend");
    out["reasons"] = reasons;
    return out;
}

// Compare by division or exact cross-products, avoiding overflow and rounded CPA.
py::list review_reasons(py::object spend, py::object target, py::object credit, bool mismatch) {
    auto cost = units(spend), goal = units(target);
    if (!goal) throw py::value_error("Target must be positive");
    auto events = number(credit);
    py::list reasons;
    if (events.equal(py::int_(0))) {
        if (mismatch && cost >= goal) reasons.append("business_intent_mismatch");
        if (cost / goal >= 3) reasons.append("zero_events_at_3x_target");
    } else if (events >= py::int_(3) &&
               events * target * py::int_(3) <= spend * py::int_(2)) {
        reasons.append("high_cpa");
    }
    return reasons;
}

py::dict evidence(py::object spend, py::object clicks, py::object successes,
                  py::object target, py::object verified) {
    auto cost = units(spend), n = units(clicks), goal = units(target);
    if (!goal) throw py::value_error("Target must be positive");
    py::dict out;
    out["posterior_mean"] = py::none();
    out["p_zero_at_target"] = py::none();
    out["reason"] = py::none();
    if (!verified.is(py::bool_(true))) {
        out["reason"] = "binary_verification_required";
        return out;
    }
    auto x = units(successes);
    if (x > n) throw py::value_error("Successes exceed clicks");
    if (!n) {
        out["reason"] = "no_clicks";
        return out;
    }
    out["posterior_mean"] = (1.0 + x) / (20.0 + n);
    if (x || !cost) return out;
    // Compare without overflowing n * goal.
    if (cost / n > goal || (cost / n == goal && cost % n)) {
        out["reason"] = "target_unreachable_at_observed_cpc";
        return out;
    }
    long double p = static_cast<long double>(cost) / n / goal;
    long double prob = p >= 1 ? 0 : std::exp(n * std::log1p(-p));
    out["p_zero_at_target"] = prob;
    if (prob <= 0.05L) out["reason"] = "zero_unlikely_at_target";
    return out;
}
}

void bind_metrics(py::module_ &m) {
    using py::arg;
    m.def("review_reasons", &review_reasons, arg("spend_micros"), arg("target_micros"),
          arg("credit"), arg("eligible_mismatch"));
    m.def("plan", &plan, arg("price_micros"), arg("gross_margin"), arg("payback_months"),
          arg("other_cac_micros"), arg("trial_to_paid") = py::none());
    m.def("metrics", &metrics, arg("spend_micros"), arg("clicks"), arg("impressions"),
          arg("credit"), arg("revenue_micros") = py::none());
    m.def("binary_evidence", &evidence, arg("spend_micros"), arg("clicks"), arg("successes"),
          arg("target_micros"), py::kw_only(), arg("binary_verified") = false);
}
