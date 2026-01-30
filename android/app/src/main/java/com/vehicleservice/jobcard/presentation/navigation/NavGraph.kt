package com.vehicleservice.jobcard.presentation.navigation

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.vehicleservice.jobcard.domain.model.Vehicle
import com.vehicleservice.jobcard.presentation.auth.AuthViewModel
import com.vehicleservice.jobcard.presentation.auth.LoginScreen
import com.vehicleservice.jobcard.presentation.auth.OtpScreen
import com.vehicleservice.jobcard.presentation.home.HomeScreen
import com.vehicleservice.jobcard.presentation.jobcard.InputMethodScreen
import com.vehicleservice.jobcard.presentation.jobcard.JobCardDetailScreen
import com.vehicleservice.jobcard.presentation.jobcard.TextInputScreen
import com.vehicleservice.jobcard.presentation.jobcard.VoiceRecordingScreen
import com.vehicleservice.jobcard.presentation.vehicle.VehicleFormScreen
import com.vehicleservice.jobcard.presentation.vehicle.VehicleSearchScreen
import com.vehicleservice.jobcard.presentation.vehicle.VehicleViewModel
import com.vehicleservice.jobcard.presentation.customer.CustomerReportScreen
import com.vehicleservice.jobcard.presentation.customer.CustomerDashboardScreen
import com.vehicleservice.jobcard.presentation.dealer.DealerDashboardScreen
import com.vehicleservice.jobcard.presentation.dealer.DealerJobCardScreen
import com.vehicleservice.jobcard.presentation.technician.TechnicianDashboardScreen
import com.vehicleservice.jobcard.presentation.conversation.ConversationScreen
import com.vehicleservice.jobcard.presentation.demo.DemoDashboardScreen
import com.vehicleservice.jobcard.presentation.technician.GuidedRepairScreen
import com.vehicleservice.jobcard.presentation.technician.TechnicianJobCardScreen
import com.vehicleservice.jobcard.presentation.checkin.VehicleCheckinScreen
import com.vehicleservice.jobcard.domain.model.UserRole

@Composable
fun NavGraph() {
    val navController = rememberNavController()
    val authViewModel: AuthViewModel = hiltViewModel()

    // Use null as initial to indicate "loading/unknown" state
    val isLoggedIn by authViewModel.isLoggedIn.collectAsState(initial = null)
    val currentUser by authViewModel.currentUser.collectAsState()

    // Show loading spinner while session is being checked from DataStore
    if (isLoggedIn == null) {
        Box(
            modifier = Modifier.fillMaxSize(),
            contentAlignment = Alignment.Center
        ) {
            CircularProgressIndicator()
        }
        return
    }

    // Determine start destination based on login status
    // Using DemoDashboard for demo purposes - shows all 3 roles in tabs
    val startDestination = if (isLoggedIn == true) {
        Screen.DemoDashboard.route
    } else {
        Screen.Login.route
    }

    NavHost(
        navController = navController,
        startDestination = startDestination
    ) {
        composable(Screen.Login.route) {
            LoginScreen(
                onNavigateToOtp = { phone, devOtp ->
                    navController.navigate(Screen.Otp.createRoute(phone, devOtp))
                }
            )
        }

        composable(
            route = Screen.Otp.route,
            arguments = listOf(
                navArgument("phone") { type = NavType.StringType },
                navArgument("devOtp") {
                    type = NavType.StringType
                    nullable = true
                    defaultValue = null
                }
            )
        ) { backStackEntry ->
            val phone = backStackEntry.arguments?.getString("phone") ?: ""
            val devOtp = backStackEntry.arguments?.getString("devOtp")
            OtpScreen(
                phone = phone,
                devOtp = devOtp,
                onNavigateBack = { navController.popBackStack() },
                onLoginSuccess = {
                    // Navigate to DemoDashboard for demo purposes
                    navController.navigate(Screen.DemoDashboard.route) {
                        popUpTo(Screen.Login.route) { inclusive = true }
                    }
                }
            )
        }

        composable(Screen.Home.route) {
            HomeScreen(
                onNavigateToReportIssue = {
                    // Navigate to new AI Conversation screen
                    navController.navigate(Screen.Conversation.route)
                },
                onNavigateToJobCard = { id ->
                    navController.navigate(Screen.JobCardDetail.createRoute(id))
                },
                onLogout = {
                    navController.navigate(Screen.Login.route) {
                        popUpTo(Screen.Home.route) { inclusive = true }
                    }
                }
            )
        }

        // =====================================================
        // Demo Dashboard (Unified view for demo purposes)
        // =====================================================

        composable(Screen.DemoDashboard.route) {
            DemoDashboardScreen(
                onNavigateToConversation = {
                    navController.navigate(Screen.Conversation.route)
                },
                onNavigateToTextForm = {
                    navController.navigate(Screen.TextInput.route)
                },
                onNavigateToJobCard = { id ->
                    navController.navigate(Screen.JobCardDetail.createRoute(id))
                },
                onNavigateToDealerJobCard = { id ->
                    navController.navigate(Screen.DealerJobCardDetail.createRoute(id))
                },
                onNavigateToTechnicianJobCard = { id ->
                    navController.navigate(Screen.InspectionForm.createRoute(id))
                },
                onLogout = {
                    navController.navigate(Screen.Login.route) {
                        popUpTo(Screen.DemoDashboard.route) { inclusive = true }
                    }
                }
            )
        }

        composable(Screen.CustomerReport.route) {
            CustomerReportScreen(
                onNavigateBack = { navController.popBackStack() },
                onJobCardCreated = { jobCardId ->
                    navController.navigate(Screen.JobCardDetail.createRoute(jobCardId)) {
                        popUpTo(Screen.Home.route)
                    }
                }
            )
        }

        composable(Screen.Conversation.route) {
            ConversationScreen(
                onComplete = { jobCardId ->
                    navController.navigate(Screen.JobCardDetail.createRoute(jobCardId)) {
                        popUpTo(Screen.DemoDashboard.route)
                    }
                },
                onCancel = {
                    navController.popBackStack()
                }
            )
        }

        composable(Screen.VehicleSearch.route) {
            val vehicleViewModel: VehicleViewModel = hiltViewModel()
            VehicleSearchScreen(
                viewModel = vehicleViewModel,
                onNavigateBack = { navController.popBackStack() },
                onVehicleSelected = { vehicle ->
                    navController.navigate(
                        Screen.InputMethod.createRoute(vehicle.id ?: "", vehicle.registrationNumber ?: "")
                    )
                },
                onNavigateToVehicleForm = {
                    navController.navigate(Screen.VehicleForm.route)
                }
            )
        }

        composable(Screen.VehicleForm.route) {
            val parentEntry = remember(navController) {
                navController.getBackStackEntry(Screen.VehicleSearch.route)
            }
            val vehicleViewModel: VehicleViewModel = hiltViewModel(parentEntry)

            VehicleFormScreen(
                viewModel = vehicleViewModel,
                onNavigateBack = { navController.popBackStack() },
                onVehicleCreated = { vehicle ->
                    navController.popBackStack()
                    navController.navigate(
                        Screen.InputMethod.createRoute(vehicle.id ?: "", vehicle.registrationNumber ?: "")
                    )
                }
            )
        }

        composable(
            route = Screen.InputMethod.route,
            arguments = listOf(
                navArgument("vehicleId") { type = NavType.StringType },
                navArgument("registrationNumber") { type = NavType.StringType }
            )
        ) { backStackEntry ->
            val vehicleId = backStackEntry.arguments?.getString("vehicleId") ?: ""
            val registrationNumber = backStackEntry.arguments?.getString("registrationNumber") ?: ""

            // Create a temporary vehicle object for display
            val vehicle = Vehicle(
                id = vehicleId,
                registrationNumber = registrationNumber,
                make = null,
                model = null,
                variant = null,
                year = null,
                color = null,
                vin = null,
                engineNumber = null,
                customerName = null,
                customerPhone = null,
                customerEmail = null,
                customerAddress = null
            )

            InputMethodScreen(
                vehicle = vehicle,
                onNavigateBack = { navController.popBackStack() },
                onNavigateToVoice = {
                    navController.navigate(Screen.VoiceRecording.route)
                },
                onNavigateToText = {
                    navController.navigate(Screen.TextInput.route)
                }
            )
        }

        composable(Screen.VoiceRecording.route) {
            VoiceRecordingScreen(
                onNavigateBack = { navController.popBackStack() },
                onJobCardCreated = { jobCardId ->
                    navController.navigate(Screen.JobCardDetail.createRoute(jobCardId)) {
                        popUpTo(Screen.DemoDashboard.route)
                    }
                }
            )
        }

        composable(Screen.TextInput.route) {
            TextInputScreen(
                onNavigateBack = { navController.popBackStack() },
                onJobCardCreated = { jobCardId ->
                    navController.navigate(Screen.JobCardDetail.createRoute(jobCardId)) {
                        popUpTo(Screen.DemoDashboard.route)
                    }
                }
            )
        }

        composable(
            route = Screen.JobCardDetail.route,
            arguments = listOf(navArgument("id") { type = NavType.StringType })
        ) {
            JobCardDetailScreen(
                onNavigateBack = { navController.popBackStack() }
            )
        }

        // Dealer Job Card Detail (for dealer-level job cards with form)
        composable(
            route = Screen.DealerJobCardDetail.route,
            arguments = listOf(navArgument("id") { type = NavType.StringType })
        ) {
            DealerJobCardScreen(
                onNavigateBack = { navController.popBackStack() },
                onNavigateToCheckin = { id ->
                    navController.navigate(Screen.VehicleCheckin.createRoute(id))
                }
            )
        }

        // =====================================================
        // Role-Based Dashboard Screens
        // =====================================================

        composable(Screen.CustomerDashboard.route) {
            CustomerDashboardScreen(
                onNavigateToReportIssue = {
                    navController.navigate(Screen.Conversation.route)
                },
                onNavigateToJobCard = { id ->
                    navController.navigate(Screen.JobCardDetail.createRoute(id))
                },
                onNavigateToQuoteApproval = { id ->
                    navController.navigate(Screen.QuoteApproval.createRoute(id))
                },
                onLogout = {
                    navController.navigate(Screen.Login.route) {
                        popUpTo(Screen.CustomerDashboard.route) { inclusive = true }
                    }
                }
            )
        }

        composable(Screen.DealerDashboard.route) {
            DealerDashboardScreen(
                onNavigateToJobCard = { id ->
                    navController.navigate(Screen.JobCardDetail.createRoute(id))
                },
                onNavigateToAssignTechnician = { id ->
                    navController.navigate(Screen.AssignTechnician.createRoute(id))
                },
                onLogout = {
                    navController.navigate(Screen.Login.route) {
                        popUpTo(Screen.DealerDashboard.route) { inclusive = true }
                    }
                }
            )
        }

        composable(Screen.TechnicianDashboard.route) {
            TechnicianDashboardScreen(
                onNavigateToInspection = { id ->
                    navController.navigate(Screen.InspectionForm.createRoute(id))
                },
                onNavigateToJobCard = { id ->
                    navController.navigate(Screen.JobCardDetail.createRoute(id))
                },
                onLogout = {
                    navController.navigate(Screen.Login.route) {
                        popUpTo(Screen.TechnicianDashboard.route) { inclusive = true }
                    }
                }
            )
        }

        // Placeholder for Quote Approval screen
        composable(
            route = Screen.QuoteApproval.route,
            arguments = listOf(navArgument("id") { type = NavType.StringType })
        ) {
            // TODO: Implement QuoteApprovalScreen
            JobCardDetailScreen(
                onNavigateBack = { navController.popBackStack() }
            )
        }

        // Placeholder for Assign Technician screen
        composable(
            route = Screen.AssignTechnician.route,
            arguments = listOf(navArgument("id") { type = NavType.StringType })
        ) {
            // TODO: Implement AssignTechnicianScreen
            JobCardDetailScreen(
                onNavigateBack = { navController.popBackStack() }
            )
        }

        // Technician Inspection Form screen
        composable(
            route = Screen.InspectionForm.route,
            arguments = listOf(navArgument("id") { type = NavType.StringType })
        ) {
            TechnicianJobCardScreen(
                onNavigateBack = { navController.popBackStack() },
                onNavigateToGuidedRepair = { id ->
                    navController.navigate(Screen.GuidedRepair.createRoute(id))
                }
            )
        }

        // Guided Repair step-by-step walkthrough
        composable(
            route = Screen.GuidedRepair.route,
            arguments = listOf(navArgument("id") { type = NavType.StringType })
        ) {
            GuidedRepairScreen(
                onNavigateBack = { navController.popBackStack() }
            )
        }

        // Vehicle Check-In with body diagram
        composable(
            route = Screen.VehicleCheckin.route,
            arguments = listOf(navArgument("id") { type = NavType.StringType })
        ) {
            VehicleCheckinScreen(
                onNavigateBack = { navController.popBackStack() }
            )
        }
    }
}
