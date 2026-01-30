package com.vehicleservice.jobcard.presentation.navigation

sealed class Screen(val route: String) {
    data object Login : Screen("login")
    data object Otp : Screen("otp/{phone}?devOtp={devOtp}") {
        fun createRoute(phone: String, devOtp: String? = null): String {
            return if (devOtp != null) "otp/$phone?devOtp=$devOtp" else "otp/$phone"
        }
    }
    data object Home : Screen("home")
    data object VehicleSearch : Screen("vehicle_search")
    data object VehicleForm : Screen("vehicle_form")
    data object InputMethod : Screen("input_method/{vehicleId}/{registrationNumber}") {
        fun createRoute(vehicleId: String, registrationNumber: String) =
            "input_method/$vehicleId/$registrationNumber"
    }
    data object VoiceRecording : Screen("voice_recording")
    data object TextInput : Screen("text_input")
    data object JobCardDetail : Screen("job_card/{id}") {
        fun createRoute(id: String) = "job_card/$id"
    }
    data object CustomerReport : Screen("customer_report")
    data object Conversation : Screen("conversation")

    // =====================================================
    // Demo Dashboard (Unified view for demo purposes)
    // =====================================================

    /** Demo dashboard with bottom nav (Home/Settings) and top tabs (Customer/Dealer/Technician) */
    data object DemoDashboard : Screen("demo_dashboard")

    // =====================================================
    // Role-Based Dashboard Screens
    // =====================================================

    /** Customer role: View their job cards and status */
    data object CustomerDashboard : Screen("customer_dashboard")

    /** Dealer role: 4-tab dashboard (New, Ready, Inspection, Work Queue) */
    data object DealerDashboard : Screen("dealer_dashboard")

    /** Technician role: 2-tab dashboard (Assigned, Completed) */
    data object TechnicianDashboard : Screen("technician_dashboard")

    // =====================================================
    // Dealer Workflow Screens
    // =====================================================

    /** View customer-level job card and process with AI */
    data object DealerJobCardDetail : Screen("dealer_job_card/{id}") {
        fun createRoute(id: String) = "dealer_job_card/$id"
    }

    /** Assign technician to a dealer-level job card */
    data object AssignTechnician : Screen("assign_technician/{id}") {
        fun createRoute(id: String) = "assign_technician/$id"
    }

    // =====================================================
    // Technician Workflow Screens
    // =====================================================

    /** Technician inspection form for a job card */
    data object InspectionForm : Screen("inspection_form/{id}") {
        fun createRoute(id: String) = "inspection_form/$id"
    }

    /** Guided repair step-by-step walkthrough */
    data object GuidedRepair : Screen("guided_repair/{id}") {
        fun createRoute(id: String) = "guided_repair/$id"
    }

    // =====================================================
    // Vehicle Check-In Screens
    // =====================================================

    /** Vehicle check-in with body diagram, fuel level, photos, AI analysis */
    data object VehicleCheckin : Screen("vehicle_checkin/{id}") {
        fun createRoute(id: String) = "vehicle_checkin/$id"
    }

    // =====================================================
    // Customer Approval Screens
    // =====================================================

    /** Customer reviews and approves quote */
    data object QuoteApproval : Screen("quote_approval/{id}") {
        fun createRoute(id: String) = "quote_approval/$id"
    }
}
