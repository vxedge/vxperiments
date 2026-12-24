// SPDX-License-Identifier: Apache-2.0
#include "vehicle_gen.h"
#include "score/mw/com/rust/score_com_cpp_bridge/register_interface.h"

BEGIN_EXPORT_MW_COM_INTERFACE(VehicleDynamicsService, ::vehicle::VehicleDynamicsProxy, ::vehicle::VehicleDynamicsSkeleton)
EXPORT_MW_COM_EVENT(::vehicle::SpeedSample, speed)
EXPORT_MW_COM_EVENT(::vehicle::TargetSpeed, target_speed)
EXPORT_MW_COM_EVENT(::vehicle::CruiseControlEnabled, cruise_control_enabled)
END_EXPORT_MW_COM_INTERFACE()

EXPORT_MW_COM_TYPE(SpeedSample, ::vehicle::SpeedSample)
EXPORT_MW_COM_TYPE(TargetSpeed, ::vehicle::TargetSpeed)
EXPORT_MW_COM_TYPE(CruiseControlEnabled, ::vehicle::CruiseControlEnabled)
