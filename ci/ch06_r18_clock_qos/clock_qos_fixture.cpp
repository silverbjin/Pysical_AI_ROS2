// Focused rclcpp reproduction: late clock event vs construction override.
#include <chrono>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#include "rclcpp/rclcpp.hpp"
#include "rclcpp/exceptions.hpp"
#include "rosgraph_msgs/msg/clock.hpp"
using namespace std::chrono_literals;
int main(int argc, char **argv)
{
  rclcpp::init(argc, argv);
  int rc = 1;
  try {
    bool early = argc == 2 && std::string(argv[1]) == "early";
    auto opt = rclcpp::NodeOptions().allow_undeclared_parameters(true)
        .automatically_declare_parameters_from_overrides(true);
    if (early) opt.append_parameter_override("use_sim_time", true);
    auto child = std::make_shared<rclcpp::Node>("tem_clock_fixture", opt);
    auto source = std::make_shared<rclcpp::Node>("tem_clock_source");
    auto pub = source->create_publisher<rosgraph_msgs::msg::Clock>("/clock", rclcpp::ClockQoS());
    auto deadline = std::chrono::steady_clock::now() + 5s;
    while (child->count_subscribers("/parameter_events") == 0 &&
           std::chrono::steady_clock::now() < deadline)
      std::this_thread::sleep_for(20ms);
    if (!early) {
      std::this_thread::sleep_for(300ms);
      if (!child->set_parameter(rclcpp::Parameter("use_sim_time", true)).successful)
        throw std::runtime_error("initial use_sim_time rejected");
    }
    auto handler = child->add_on_set_parameters_callback(
      [](const std::vector<rclcpp::Parameter> & params) {
        rcl_interfaces::msg::SetParametersResult r;
        r.successful = true;
        for (const auto & p : params)
          if (p.get_name() != "trajectory_execution.allowed_start_tolerance")
            r.successful = false;
        return r;
      });
    rclcpp::executors::SingleThreadedExecutor executor;
    executor.add_node(child);
    auto end = std::chrono::steady_clock::now() + 8s;
    bool expected_exception = false, received_clock = false;
    try {
      while (std::chrono::steady_clock::now() < end) {
        rosgraph_msgs::msg::Clock msg;
        msg.clock.sec = 42;
        pub->publish(msg);
        executor.spin_some();
        if (child->get_clock()->now().nanoseconds() == 42000000000LL) {
          received_clock = true;
          break;
        }
        std::this_thread::sleep_for(25ms);
      }
    } catch (const rclcpp::exceptions::InvalidParameterValueException & e) {
      std::string error = e.what();
      std::cout << "OBSERVED_EXCEPTION=" << error << "\n";
      expected_exception = error.find("qos_overrides./clock.subscription.") != std::string::npos;
    }
    if (!early && expected_exception) {
      std::cout << "LATE_CLOCK_QOS_REJECTION_REPRODUCED\n";
      rc = 0;
    } else if (early && received_clock && !expected_exception) {
      auto unrelated = child->set_parameter(rclcpp::Parameter("unrelated_test", true));
      auto trajectory = child->set_parameter(rclcpp::Parameter("trajectory_execution.allowed_start_tolerance", 0.01));
      if (!unrelated.successful && trajectory.successful) {
        std::cout << "EARLY_CLOCK_42S_AND_PARAMETER_FILTER_PRESERVED\n";
        rc = 0;
      }
    }
    if (rc) std::cerr << "UNEXPECTED_FIXTURE_OUTCOME early=" << early
                      << " exception=" << expected_exception << " clock=" << received_clock << "\n";
    executor.remove_node(child);
  } catch (const std::exception & e) {
    std::cerr << "FIXTURE_ERROR=" << e.what() << "\n";
  }
  rclcpp::shutdown();
  return rc;
}
