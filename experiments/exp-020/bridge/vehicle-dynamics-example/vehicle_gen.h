// SPDX-License-Identifier: Apache-2.0
// The VehicleDynamicsService interface that Eclipse KUKSA's mw_com_provider is generated for.
// Layouts match mw_com_provider/generated/mw_com_provider_types.rs.
#ifndef VEHICLE_DYNAMICS_EXAMPLE_VEHICLE_GEN_H
#define VEHICLE_DYNAMICS_EXAMPLE_VEHICLE_GEN_H
#include "score/mw/com/types.h"
#include <cstdint>

namespace vehicle
{
struct SpeedSample
{
    double value;
    std::uint8_t quality;
};
struct TargetSpeed
{
    double value;
};
struct CruiseControlEnabled
{
    bool value;
};

template <typename Trait>
class VehicleDynamicsService : public Trait::Base
{
  public:
    using Trait::Base::Base;
    typename Trait::template Event<SpeedSample> speed{*this, "speed"};
    typename Trait::template Event<TargetSpeed> target_speed{*this, "target_speed"};
    typename Trait::template Event<CruiseControlEnabled> cruise_control_enabled{*this, "cruise_control_enabled"};
};
using VehicleDynamicsProxy = score::mw::com::AsProxy<VehicleDynamicsService>;
using VehicleDynamicsSkeleton = score::mw::com::AsSkeleton<VehicleDynamicsService>;
}  // namespace vehicle
#endif
