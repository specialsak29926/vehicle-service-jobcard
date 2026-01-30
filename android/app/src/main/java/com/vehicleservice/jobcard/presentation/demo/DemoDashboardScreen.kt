package com.vehicleservice.jobcard.presentation.demo

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.BuildConfig
import com.vehicleservice.jobcard.domain.model.CustomerType
import com.vehicleservice.jobcard.domain.model.InspectionStatus
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.model.JobCardStatus
import com.vehicleservice.jobcard.domain.model.PriorityLevel
import com.vehicleservice.jobcard.presentation.auth.AuthViewModel
import com.vehicleservice.jobcard.presentation.auth.SettingsViewModel

// Bottom navigation tabs
enum class DemoBottomTab {
    HOME, SETTINGS
}

// Top tabs within Home screen
enum class DemoTopTab {
    CUSTOMER, DEALER, TECHNICIAN
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DemoDashboardScreen(
    authViewModel: AuthViewModel = hiltViewModel(),
    settingsViewModel: SettingsViewModel = hiltViewModel(),
    demoViewModel: DemoDashboardViewModel = hiltViewModel(),
    onNavigateToConversation: () -> Unit,
    onNavigateToTextForm: () -> Unit,
    onNavigateToJobCard: (String) -> Unit,
    onNavigateToDealerJobCard: (String) -> Unit,
    onNavigateToTechnicianJobCard: (String) -> Unit = {},  // Navigate to inspection form
    onLogout: () -> Unit
) {
    var selectedBottomTab by remember { mutableStateOf(DemoBottomTab.HOME) }
    var selectedTopTab by remember { mutableIntStateOf(0) }
    val demoState by demoViewModel.state.collectAsState()
    var showLogoutDialog by remember { mutableStateOf(false) }

    // Logout confirmation dialog
    if (showLogoutDialog) {
        AlertDialog(
            onDismissRequest = { showLogoutDialog = false },
            title = { Text("Logout") },
            text = { Text("Are you sure you want to logout?") },
            confirmButton = {
                TextButton(
                    onClick = {
                        authViewModel.logout()
                        showLogoutDialog = false
                        onLogout()
                    }
                ) {
                    Text("Logout")
                }
            },
            dismissButton = {
                TextButton(onClick = { showLogoutDialog = false }) {
                    Text("Cancel")
                }
            }
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Text(
                        when (selectedBottomTab) {
                            DemoBottomTab.HOME -> "Vehicle Service Demo"
                            DemoBottomTab.SETTINGS -> "Settings"
                        }
                    )
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    titleContentColor = MaterialTheme.colorScheme.onPrimary
                )
            )
        },
        bottomBar = {
            NavigationBar {
                NavigationBarItem(
                    selected = selectedBottomTab == DemoBottomTab.HOME,
                    onClick = { selectedBottomTab = DemoBottomTab.HOME },
                    icon = { Icon(Icons.Default.Home, contentDescription = "Home") },
                    label = { Text("Home") }
                )
                NavigationBarItem(
                    selected = selectedBottomTab == DemoBottomTab.SETTINGS,
                    onClick = { selectedBottomTab = DemoBottomTab.SETTINGS },
                    icon = { Icon(Icons.Default.Settings, contentDescription = "Settings") },
                    label = { Text("Settings") }
                )
            }
        }
    ) { paddingValues ->
        when (selectedBottomTab) {
            DemoBottomTab.HOME -> {
                Column(modifier = Modifier.padding(paddingValues)) {
                    // Top TabRow for Customer/Dealer/Technician
                    TabRow(selectedTabIndex = selectedTopTab) {
                        Tab(
                            selected = selectedTopTab == 0,
                            onClick = { selectedTopTab = 0 },
                            text = { Text("Customer") },
                            icon = { Icon(Icons.Default.Person, contentDescription = null) }
                        )
                        Tab(
                            selected = selectedTopTab == 1,
                            onClick = { selectedTopTab = 1 },
                            text = { Text("Dealer") },
                            icon = { Icon(Icons.Default.Store, contentDescription = null) }
                        )
                        Tab(
                            selected = selectedTopTab == 2,
                            onClick = { selectedTopTab = 2 },
                            text = { Text("Technician") },
                            icon = { Icon(Icons.Default.Build, contentDescription = null) }
                        )
                    }

                    // Content based on selected top tab
                    when (selectedTopTab) {
                        0 -> CustomerTabContent(
                            state = demoState,
                            onNavigateToConversation = onNavigateToConversation,
                            onNavigateToTextForm = onNavigateToTextForm,
                            onNavigateToJobCard = onNavigateToJobCard,
                            onProcessWithAI = { jobCardId -> demoViewModel.processWithAI(jobCardId) },
                            onRefresh = { demoViewModel.refresh() }
                        )
                        1 -> DealerTabContent(
                            state = demoState,
                            onNavigateToJobCard = onNavigateToDealerJobCard,
                            onRefresh = { demoViewModel.refresh() }
                        )
                        2 -> TechnicianTabContent(
                            state = demoState,
                            onNavigateToJobCard = onNavigateToTechnicianJobCard,
                            onRefresh = { demoViewModel.refresh() }
                        )
                    }
                }
            }
            DemoBottomTab.SETTINGS -> {
                SettingsContent(
                    modifier = Modifier.padding(paddingValues),
                    settingsViewModel = settingsViewModel,
                    onLogoutClick = { showLogoutDialog = true }
                )
            }
        }
    }
}

// =====================================================
// Customer Tab Content
// =====================================================

@Composable
private fun CustomerTabContent(
    state: DemoDashboardState,
    onNavigateToConversation: () -> Unit,
    onNavigateToTextForm: () -> Unit,
    onNavigateToJobCard: (String) -> Unit,
    onProcessWithAI: (String) -> Unit,
    onRefresh: () -> Unit
) {
    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // Report Issue Section - Primary Action
        item {
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(
                    containerColor = MaterialTheme.colorScheme.primaryContainer
                ),
                shape = RoundedCornerShape(16.dp)
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(20.dp)
                ) {
                    Text(
                        text = "Report New Issue",
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onPrimaryContainer
                    )
                    Text(
                        text = "Describe your vehicle problem",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onPrimaryContainer.copy(alpha = 0.7f)
                    )

                    Spacer(modifier = Modifier.height(16.dp))

                    // Two options: Voice and Form
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        // Voice Input Card
                        Card(
                            modifier = Modifier
                                .weight(1f)
                                .clickable(onClick = onNavigateToConversation),
                            colors = CardDefaults.cardColors(
                                containerColor = MaterialTheme.colorScheme.surface
                            )
                        ) {
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(16.dp),
                                horizontalAlignment = Alignment.CenterHorizontally
                            ) {
                                Icon(
                                    imageVector = Icons.Default.Mic,
                                    contentDescription = "Voice Input",
                                    modifier = Modifier.size(48.dp),
                                    tint = MaterialTheme.colorScheme.primary
                                )
                                Spacer(modifier = Modifier.height(8.dp))
                                Text(
                                    text = "Voice",
                                    style = MaterialTheme.typography.titleMedium,
                                    fontWeight = FontWeight.SemiBold
                                )
                                Text(
                                    text = "AI Conversation",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                        }

                        // Text Form Card
                        Card(
                            modifier = Modifier
                                .weight(1f)
                                .clickable(onClick = onNavigateToTextForm),
                            colors = CardDefaults.cardColors(
                                containerColor = MaterialTheme.colorScheme.surface
                            )
                        ) {
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(16.dp),
                                horizontalAlignment = Alignment.CenterHorizontally
                            ) {
                                Icon(
                                    imageVector = Icons.Default.Edit,
                                    contentDescription = "Text Form",
                                    modifier = Modifier.size(48.dp),
                                    tint = MaterialTheme.colorScheme.secondary
                                )
                                Spacer(modifier = Modifier.height(8.dp))
                                Text(
                                    text = "Form",
                                    style = MaterialTheme.typography.titleMedium,
                                    fontWeight = FontWeight.SemiBold
                                )
                                Text(
                                    text = "Text Input",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                        }
                    }
                }
            }
        }

        // Section Header with refresh
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "Customer Submissions",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.SemiBold
                )
                if (state.isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(20.dp),
                        strokeWidth = 2.dp
                    )
                } else {
                    IconButton(onClick = onRefresh) {
                        Icon(Icons.Default.Refresh, contentDescription = "Refresh")
                    }
                }
            }
        }

        // Error state
        if (state.error != null) {
            item {
                ErrorCard(error = state.error)
            }
        }

        // Job cards list or empty state
        if (state.customerJobCards.isEmpty() && !state.isLoading) {
            item {
                EmptyStateCard(
                    icon = Icons.Default.Inbox,
                    title = "No submissions yet",
                    subtitle = "Report an issue to see it here"
                )
            }
        } else {
            items(state.customerJobCards) { jobCard ->
                CustomerJobCardItem(
                    jobCard = jobCard,
                    isProcessing = state.isLoading,
                    onClick = { onNavigateToJobCard(jobCard.id) },
                    onProcessWithAI = { onProcessWithAI(jobCard.id) }
                )
            }
        }
    }
}

@Composable
private fun CustomerJobCardItem(
    jobCard: JobCard,
    isProcessing: Boolean,
    onClick: () -> Unit,
    onProcessWithAI: () -> Unit
) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick),
        shape = RoundedCornerShape(12.dp)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp)
        ) {
            // Header: Customer info + Status
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    // Use customer-level fields first, fallback to vehicle
                    Text(
                        text = jobCard.customerName
                            ?: jobCard.vehicle?.customerName
                            ?: "Customer",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.SemiBold
                    )
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(
                            Icons.Default.Phone,
                            contentDescription = null,
                            modifier = Modifier.size(14.dp),
                            tint = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                        Spacer(modifier = Modifier.width(4.dp))
                        Text(
                            text = jobCard.customerPhone
                                ?: jobCard.vehicle?.customerPhone
                                ?: "No phone",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
                Column(horizontalAlignment = Alignment.End) {
                    // Show current level as primary indicator
                    jobCard.level?.let { level ->
                        Surface(
                            color = when (level) {
                                com.vehicleservice.jobcard.domain.model.JobCardLevel.CUSTOMER -> Color(0xFF2196F3)
                                com.vehicleservice.jobcard.domain.model.JobCardLevel.DEALER -> Color(0xFFFF9800)
                                com.vehicleservice.jobcard.domain.model.JobCardLevel.TECHNICIAN -> Color(0xFF4CAF50)
                            },
                            shape = RoundedCornerShape(8.dp)
                        ) {
                            Text(
                                text = when (level) {
                                    com.vehicleservice.jobcard.domain.model.JobCardLevel.CUSTOMER -> "Customer"
                                    com.vehicleservice.jobcard.domain.model.JobCardLevel.DEALER -> "@ Dealer"
                                    com.vehicleservice.jobcard.domain.model.JobCardLevel.TECHNICIAN -> "@ Technician"
                                },
                                style = MaterialTheme.typography.labelSmall,
                                color = Color.White,
                                fontWeight = FontWeight.Bold,
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
                            )
                        }
                        Spacer(modifier = Modifier.height(4.dp))
                    }
                    StatusChip(status = jobCard.status)
                    // Customer type badge
                    jobCard.customerType?.let { type ->
                        Spacer(modifier = Modifier.height(4.dp))
                        Surface(
                            color = if (type == CustomerType.RETURNING)
                                Color(0xFF4CAF50).copy(alpha = 0.1f)
                            else
                                Color(0xFF2196F3).copy(alpha = 0.1f),
                            shape = RoundedCornerShape(8.dp)
                        ) {
                            Text(
                                text = if (type == CustomerType.RETURNING) "Returning" else "New",
                                style = MaterialTheme.typography.labelSmall,
                                color = if (type == CustomerType.RETURNING)
                                    Color(0xFF4CAF50)
                                else
                                    Color(0xFF2196F3),
                                modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp)
                            )
                        }
                    }
                }
            }

            Spacer(modifier = Modifier.height(12.dp))

            // Vehicle info from conversation extraction
            Card(
                colors = CardDefaults.cardColors(
                    containerColor = MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0.5f)
                )
            ) {
                Column(modifier = Modifier.padding(12.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(
                            Icons.Default.DirectionsCar,
                            contentDescription = null,
                            modifier = Modifier.size(18.dp),
                            tint = MaterialTheme.colorScheme.onSecondaryContainer
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            text = jobCard.vehicleRegistrationCollected
                                ?: jobCard.vehicle?.registrationNumber
                                ?: "No Vehicle",
                            style = MaterialTheme.typography.titleSmall,
                            fontWeight = FontWeight.SemiBold,
                            color = MaterialTheme.colorScheme.onSecondaryContainer
                        )
                    }

                    // Vehicle make/model/year from conversation
                    val vehicleDetails = buildString {
                        jobCard.vehicleMakeCollected?.let { append(it) }
                        jobCard.vehicleModelCollected?.let {
                            if (isNotEmpty()) append(" ")
                            append(it)
                        }
                        jobCard.vehicleYearCollected?.let {
                            if (isNotEmpty()) append(" (")
                            append(it)
                            if (jobCard.vehicleMakeCollected != null || jobCard.vehicleModelCollected != null) append(")")
                        }
                    }.ifEmpty {
                        // Fallback to vehicle object
                        buildString {
                            jobCard.vehicle?.make?.let { append(it) }
                            jobCard.vehicle?.model?.let {
                                if (isNotEmpty()) append(" ")
                                append(it)
                            }
                        }
                    }

                    if (vehicleDetails.isNotEmpty()) {
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(
                            text = vehicleDetails,
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSecondaryContainer
                        )
                    }

                    // Mileage if available
                    jobCard.vehicleMileageCollected?.let { mileage ->
                        Spacer(modifier = Modifier.height(4.dp))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(
                                Icons.Default.Speed,
                                contentDescription = null,
                                modifier = Modifier.size(14.dp),
                                tint = MaterialTheme.colorScheme.onSecondaryContainer.copy(alpha = 0.7f)
                            )
                            Spacer(modifier = Modifier.width(4.dp))
                            Text(
                                text = "$mileage km",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSecondaryContainer.copy(alpha = 0.7f)
                            )
                        }
                    }
                }
            }

            // Problem description - use rawCustomerComplaint first
            val problemDescription = jobCard.rawCustomerComplaint
                ?: jobCard.transcript
                ?: jobCard.textInput
            problemDescription?.let { desc ->
                Spacer(modifier = Modifier.height(12.dp))
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.errorContainer.copy(alpha = 0.3f)
                    )
                ) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(
                                Icons.Default.RecordVoiceOver,
                                contentDescription = null,
                                modifier = Modifier.size(16.dp),
                                tint = MaterialTheme.colorScheme.error
                            )
                            Spacer(modifier = Modifier.width(4.dp))
                            Text(
                                text = "Customer Complaint",
                                style = MaterialTheme.typography.labelMedium,
                                fontWeight = FontWeight.SemiBold,
                                color = MaterialTheme.colorScheme.error
                            )
                        }
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(
                            text = "\"$desc\"",
                            style = MaterialTheme.typography.bodySmall,
                            maxLines = 4,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
            }

            // Service history for returning customers
            jobCard.serviceHistoryContext?.let { history ->
                if ((history.totalVisits ?: 0) > 0) {
                    Spacer(modifier = Modifier.height(8.dp))
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Icon(
                            Icons.Default.History,
                            contentDescription = null,
                            modifier = Modifier.size(14.dp),
                            tint = MaterialTheme.colorScheme.outline
                        )
                        Spacer(modifier = Modifier.width(4.dp))
                        Text(
                            text = "${history.totalVisits} previous visits",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.outline
                        )
                        history.lastVisitDate?.let { date ->
                            Text(
                                text = " | Last: ${date.take(10)}",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.outline
                            )
                        }
                    }
                }
            }

            // Cost estimate range (shown after AI processing)
            jobCard.estimatedCostRange?.let { range ->
                if (range.minInr != null && range.maxInr != null) {
                    Spacer(modifier = Modifier.height(8.dp))
                    Surface(
                        color = Color(0xFF1B5E20).copy(alpha = 0.1f),
                        shape = RoundedCornerShape(8.dp)
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                Icons.Default.Payments,
                                contentDescription = null,
                                modifier = Modifier.size(16.dp),
                                tint = Color(0xFF2E7D32)
                            )
                            Spacer(modifier = Modifier.width(4.dp))
                            Text(
                                text = "Estimated: Rs. ${"%,d".format(range.minInr)} - ${"%,d".format(range.maxInr)}",
                                style = MaterialTheme.typography.labelMedium,
                                fontWeight = FontWeight.SemiBold,
                                color = Color(0xFF2E7D32)
                            )
                        }
                    }
                }
            }

            // Date
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = jobCard.createdAt.take(16).replace("T", " "),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.outline
            )

            // Process with AI button - only show for CUSTOMER level jobs
            if (jobCard.level == com.vehicleservice.jobcard.domain.model.JobCardLevel.CUSTOMER) {
                Spacer(modifier = Modifier.height(12.dp))
                Button(
                    onClick = onProcessWithAI,
                    enabled = !isProcessing,
                    modifier = Modifier.fillMaxWidth(),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = MaterialTheme.colorScheme.primary
                    )
                ) {
                    if (isProcessing) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(20.dp),
                            color = MaterialTheme.colorScheme.onPrimary,
                            strokeWidth = 2.dp
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text("Processing...")
                    } else {
                        Icon(
                            Icons.Default.SmartToy,
                            contentDescription = null,
                            modifier = Modifier.size(20.dp)
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text("Process with AI → Dealer")
                    }
                }
            } else {
                // Show info text for processed jobs
                Spacer(modifier = Modifier.height(12.dp))
                Surface(
                    color = MaterialTheme.colorScheme.surfaceVariant,
                    shape = RoundedCornerShape(8.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Row(
                        modifier = Modifier.padding(12.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(
                            Icons.Default.CheckCircle,
                            contentDescription = null,
                            modifier = Modifier.size(20.dp),
                            tint = Color(0xFF4CAF50)
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            text = when (jobCard.level) {
                                com.vehicleservice.jobcard.domain.model.JobCardLevel.DEALER -> "Processed - At Dealer Review"
                                com.vehicleservice.jobcard.domain.model.JobCardLevel.TECHNICIAN -> "Processed - At Technician"
                                else -> "Processed"
                            },
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
        }
    }
}

// =====================================================
// Dealer Tab Content
// =====================================================

@Composable
private fun DealerTabContent(
    state: DemoDashboardState,
    onNavigateToJobCard: (String) -> Unit,
    onRefresh: () -> Unit
) {
    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // Section Header with refresh
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Text(
                        text = "Dealer Queue",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.SemiBold
                    )
                    Text(
                        text = "AI-processed job cards",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
                if (state.isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(20.dp),
                        strokeWidth = 2.dp
                    )
                } else {
                    IconButton(onClick = onRefresh) {
                        Icon(Icons.Default.Refresh, contentDescription = "Refresh")
                    }
                }
            }
        }

        // Error state
        if (state.error != null) {
            item {
                ErrorCard(error = state.error)
            }
        }

        // Job cards list or empty state
        if (state.dealerJobCards.isEmpty() && !state.isLoading) {
            item {
                EmptyStateCard(
                    icon = Icons.Default.Store,
                    title = "No job cards for dealer",
                    subtitle = "Processed job cards will appear here"
                )
            }
        } else {
            items(state.dealerJobCards) { jobCard ->
                DealerJobCardItem(
                    jobCard = jobCard,
                    onClick = { onNavigateToJobCard(jobCard.id) }
                )
            }
        }
    }
}

@Composable
private fun DealerJobCardItem(
    jobCard: JobCard,
    onClick: () -> Unit
) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick),
        shape = RoundedCornerShape(12.dp)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp)
        ) {
            // Header with status
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    // Vehicle registration or make/model
                    val regNumber = jobCard.vehicleRegistrationCollected
                        ?: jobCard.vehicle?.registrationNumber
                    val vehicleInfo = listOfNotNull(
                        jobCard.vehicleMakeCollected ?: jobCard.vehicle?.make,
                        jobCard.vehicleModelCollected ?: jobCard.vehicle?.model
                    ).joinToString(" ")

                    Text(
                        text = regNumber ?: vehicleInfo.ifEmpty { "No Vehicle" },
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold
                    )
                    // Show make/model below registration if available
                    if (regNumber != null && vehicleInfo.isNotEmpty()) {
                        Text(
                            text = vehicleInfo,
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
                Column(horizontalAlignment = Alignment.End) {
                    // Show current level badge
                    jobCard.level?.let { level ->
                        Surface(
                            color = when (level) {
                                com.vehicleservice.jobcard.domain.model.JobCardLevel.CUSTOMER -> Color(0xFF2196F3)
                                com.vehicleservice.jobcard.domain.model.JobCardLevel.DEALER -> Color(0xFFFF9800)
                                com.vehicleservice.jobcard.domain.model.JobCardLevel.TECHNICIAN -> Color(0xFF4CAF50)
                            },
                            shape = RoundedCornerShape(8.dp)
                        ) {
                            Text(
                                text = when (level) {
                                    com.vehicleservice.jobcard.domain.model.JobCardLevel.CUSTOMER -> "Customer"
                                    com.vehicleservice.jobcard.domain.model.JobCardLevel.DEALER -> "Dealer"
                                    com.vehicleservice.jobcard.domain.model.JobCardLevel.TECHNICIAN -> "@ Technician"
                                },
                                style = MaterialTheme.typography.labelSmall,
                                color = Color.White,
                                fontWeight = FontWeight.Bold,
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
                            )
                        }
                        Spacer(modifier = Modifier.height(4.dp))
                    }
                    StatusChip(status = jobCard.status)
                }
            }

            // Customer info
            val customerInfo = listOfNotNull(
                jobCard.customerName ?: jobCard.vehicle?.customerName,
                jobCard.customerPhone ?: jobCard.vehicle?.customerPhone
            ).joinToString(" | ")
            if (customerInfo.isNotEmpty()) {
                Text(
                    text = customerInfo,
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            // AI Summary
            jobCard.aiSummary?.let { summary ->
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.secondaryContainer
                    )
                ) {
                    Row(
                        modifier = Modifier.padding(8.dp),
                        verticalAlignment = Alignment.Top
                    ) {
                        Icon(
                            Icons.Default.SmartToy,
                            contentDescription = null,
                            modifier = Modifier.size(16.dp),
                            tint = MaterialTheme.colorScheme.onSecondaryContainer
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            text = summary,
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSecondaryContainer,
                            maxLines = 3,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(8.dp))

            // Service type and selections
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                // Show service type with better formatting
                jobCard.structuredServiceType?.let { serviceType ->
                    val displayServiceType = when (serviceType.lowercase()) {
                        "free_service_1" -> "Free Service (1st)"
                        "free_service_2" -> "Free Service (2nd)"
                        "free_service_3" -> "Free Service (3rd)"
                        "free_service", "free" -> "Free Service"
                        "paid_service", "paid" -> "Paid Service"
                        "other_repairs", "repairs", "repair" -> "Repairs"
                        else -> serviceType.replace("_", " ").replaceFirstChar { it.uppercase() }
                    }
                    AssistChip(
                        onClick = {},
                        label = { Text(displayServiceType) },
                        leadingIcon = {
                            Icon(
                                Icons.Default.Category,
                                contentDescription = null,
                                modifier = Modifier.size(16.dp)
                            )
                        }
                    )
                }

                // Show priority level
                jobCard.priorityLevel?.let { priority ->
                    AssistChip(
                        onClick = {},
                        label = { Text(priority.name) },
                        leadingIcon = {
                            Icon(
                                Icons.Default.Flag,
                                contentDescription = null,
                                modifier = Modifier.size(16.dp)
                            )
                        }
                    )
                }
            }

            // Maintenance and repair selections
            val maintenanceCount = jobCard.maintenanceSelections?.count { it.selected } ?: 0
            val repairCount = jobCard.repairSelections?.count { it.selected } ?: 0

            if (maintenanceCount > 0 || repairCount > 0 || jobCard.issues.isNotEmpty()) {
                Spacer(modifier = Modifier.height(8.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    if (maintenanceCount > 0) {
                        AssistChip(
                            onClick = {},
                            label = { Text("$maintenanceCount Maintenance") },
                            leadingIcon = {
                                Icon(
                                    Icons.Default.BuildCircle,
                                    contentDescription = null,
                                    modifier = Modifier.size(16.dp)
                                )
                            }
                        )
                    }
                    if (repairCount > 0) {
                        AssistChip(
                            onClick = {},
                            label = { Text("$repairCount Repairs") },
                            leadingIcon = {
                                Icon(
                                    Icons.Default.Handyman,
                                    contentDescription = null,
                                    modifier = Modifier.size(16.dp)
                                )
                            }
                        )
                    }
                    if (jobCard.issues.isNotEmpty()) {
                        AssistChip(
                            onClick = {},
                            label = { Text("${jobCard.issues.size} Issues") }
                        )
                    }
                }
            }

            // Cost estimate - show range or total
            val costRange = jobCard.estimatedCostRange
            val totalCost = jobCard.totalEstimatedCost
            if (costRange != null && costRange.minInr != null && costRange.maxInr != null) {
                Spacer(modifier = Modifier.height(8.dp))
                Surface(
                    color = Color(0xFF1B5E20).copy(alpha = 0.1f),
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(
                            Icons.Default.Payments,
                            contentDescription = null,
                            modifier = Modifier.size(16.dp),
                            tint = Color(0xFF2E7D32)
                        )
                        Spacer(modifier = Modifier.width(4.dp))
                        Text(
                            text = "AI Estimate: Rs. ${"%,d".format(costRange.minInr)} - ${"%,d".format(costRange.maxInr)}",
                            style = MaterialTheme.typography.labelMedium,
                            fontWeight = FontWeight.SemiBold,
                            color = Color(0xFF2E7D32)
                        )
                    }
                }
            } else if (totalCost != null) {
                Spacer(modifier = Modifier.height(8.dp))
                Surface(
                    color = Color(0xFF1B5E20).copy(alpha = 0.1f),
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(
                            Icons.Default.Payments,
                            contentDescription = null,
                            modifier = Modifier.size(16.dp),
                            tint = Color(0xFF2E7D32)
                        )
                        Spacer(modifier = Modifier.width(4.dp))
                        Text(
                            text = "AI Estimate: ~Rs. ${"%,d".format(totalCost.toInt())}",
                            style = MaterialTheme.typography.labelMedium,
                            fontWeight = FontWeight.SemiBold,
                            color = Color(0xFF2E7D32)
                        )
                    }
                }
            }

            // Date
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = jobCard.createdAt.take(16).replace("T", " "),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.outline
            )
        }
    }
}

// =====================================================
// Technician Tab Content
// =====================================================

@Composable
private fun TechnicianTabContent(
    state: DemoDashboardState,
    onNavigateToJobCard: (String) -> Unit,
    onRefresh: () -> Unit
) {
    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // Section Header with refresh
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Text(
                        text = "Technician Inspections",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.SemiBold
                    )
                    Text(
                        text = "Diagnosis and quote details",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
                if (state.isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(20.dp),
                        strokeWidth = 2.dp
                    )
                } else {
                    IconButton(onClick = onRefresh) {
                        Icon(Icons.Default.Refresh, contentDescription = "Refresh")
                    }
                }
            }
        }

        // Error state
        if (state.error != null) {
            item {
                ErrorCard(error = state.error)
            }
        }

        // Job cards list or empty state
        if (state.technicianJobCards.isEmpty() && !state.isLoading) {
            item {
                EmptyStateCard(
                    icon = Icons.Default.Build,
                    title = "No inspections",
                    subtitle = "Completed inspections will appear here"
                )
            }
        } else {
            items(state.technicianJobCards) { jobCard ->
                TechnicianJobCardItem(
                    jobCard = jobCard,
                    onClick = { onNavigateToJobCard(jobCard.id) }
                )
            }
        }
    }
}

@Composable
private fun TechnicianJobCardItem(
    jobCard: JobCard,
    onClick: () -> Unit
) {
    val workOrder = jobCard.technicianWorkOrder

    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick),
        shape = RoundedCornerShape(12.dp)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp)
        ) {
            // Header: Vehicle + Priority badge
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                // Vehicle info
                Column(modifier = Modifier.weight(1f)) {
                    val registration = jobCard.vehicleRegistrationCollected
                        ?: jobCard.vehicle?.registrationNumber ?: "No Vehicle"
                    val vehicleDetails = buildString {
                        jobCard.vehicleMakeCollected?.let { append(it) }
                        jobCard.vehicleModelCollected?.let {
                            if (isNotEmpty()) append(" ")
                            append(it)
                        }
                    }.ifEmpty {
                        buildString {
                            jobCard.vehicle?.make?.let { append(it) }
                            jobCard.vehicle?.model?.let {
                                if (isNotEmpty()) append(" ")
                                append(it)
                            }
                        }
                    }

                    Text(
                        text = if (vehicleDetails.isNotEmpty()) "$registration - $vehicleDetails" else registration,
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold
                    )
                }

                // Priority badge
                jobCard.priorityLevel?.let { priority ->
                    val (bgColor, textColor) = when (priority) {
                        PriorityLevel.CRITICAL -> Color(0xFFF44336) to Color.White
                        PriorityLevel.HIGH -> Color(0xFFFF9800) to Color.White
                        PriorityLevel.MEDIUM -> Color(0xFF2196F3) to Color.White
                        PriorityLevel.LOW -> Color(0xFF4CAF50) to Color.White
                    }
                    Surface(
                        shape = RoundedCornerShape(4.dp),
                        color = bgColor
                    ) {
                        Text(
                            text = priority.name,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                            style = MaterialTheme.typography.labelSmall,
                            fontWeight = FontWeight.Bold,
                            color = textColor
                        )
                    }
                }
            }

            // Customer info
            val customerName = jobCard.customerName ?: workOrder?.customerInfo?.name
            val customerPhone = jobCard.customerPhone ?: workOrder?.customerInfo?.phone
            if (customerName != null || customerPhone != null) {
                Spacer(modifier = Modifier.height(2.dp))
                Text(
                    text = listOfNotNull(customerName, customerPhone).joinToString(" | "),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }

            Spacer(modifier = Modifier.height(12.dp))
            HorizontalDivider()
            Spacer(modifier = Modifier.height(12.dp))

            // Problem summary
            val problemText = workOrder?.problemSummary
                ?: jobCard.aiSummary?.take(150)
                ?: jobCard.rawCustomerComplaint?.take(150)

            if (problemText != null) {
                Text(
                    text = "Problem:",
                    style = MaterialTheme.typography.labelMedium,
                    fontWeight = FontWeight.SemiBold,
                    color = MaterialTheme.colorScheme.primary
                )
                Text(
                    text = problemText,
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurface,
                    maxLines = 2,
                    overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis
                )
                Spacer(modifier = Modifier.height(8.dp))
            }

            // Root cause (1-liner from work order)
            val rootCause = workOrder?.rootCauseAnalysis?.firstOrNull()?.cause
            if (rootCause != null) {
                Text(
                    text = "Root Cause:",
                    style = MaterialTheme.typography.labelMedium,
                    fontWeight = FontWeight.SemiBold,
                    color = Color(0xFFE65100)
                )
                Text(
                    text = rootCause,
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurface,
                    maxLines = 1,
                    overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis
                )
                Spacer(modifier = Modifier.height(8.dp))
            }

            // Action summary + time
            val actionCount = workOrder?.actionItems?.size ?: 0
            val totalTime = workOrder?.estimatedTotalTime
            if (actionCount > 0 || totalTime != null) {
                Row(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    if (actionCount > 0) {
                        Icon(
                            Icons.Default.Build,
                            contentDescription = null,
                            modifier = Modifier.size(14.dp),
                            tint = MaterialTheme.colorScheme.primary
                        )
                        Text(
                            text = "$actionCount tasks",
                            style = MaterialTheme.typography.bodySmall,
                            fontWeight = FontWeight.Medium
                        )
                    }
                    if (totalTime != null) {
                        Icon(
                            Icons.Default.Schedule,
                            contentDescription = null,
                            modifier = Modifier.size(14.dp),
                            tint = MaterialTheme.colorScheme.primary
                        )
                        Text(
                            text = "Est. $totalTime",
                            style = MaterialTheme.typography.bodySmall,
                            fontWeight = FontWeight.Medium
                        )
                    }
                }
                Spacer(modifier = Modifier.height(8.dp))
            }

            // Status chip
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                StatusChip(status = jobCard.status)
                Text(
                    text = jobCard.createdAt.take(16).replace("T", " "),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.outline
                )
            }
        }
    }
}

// =====================================================
// Settings Content
// =====================================================

@Composable
private fun SettingsContent(
    modifier: Modifier = Modifier,
    settingsViewModel: SettingsViewModel,
    onLogoutClick: () -> Unit
) {
    val settingsState by settingsViewModel.state.collectAsState()
    var showDevSettings by remember { mutableStateOf(false) }

    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        // Account Section
        item {
            Text(
                text = "Account",
                style = MaterialTheme.typography.titleSmall,
                color = MaterialTheme.colorScheme.primary,
                modifier = Modifier.padding(vertical = 8.dp)
            )
        }

        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                ListItem(
                    headlineContent = { Text("Logout") },
                    supportingContent = { Text("Sign out of your account") },
                    leadingContent = {
                        Icon(
                            Icons.Default.Logout,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.error
                        )
                    },
                    modifier = Modifier.clickable(onClick = onLogoutClick)
                )
            }
        }

        // Developer Section
        item {
            Spacer(modifier = Modifier.height(16.dp))
            Text(
                text = "Developer",
                style = MaterialTheme.typography.titleSmall,
                color = MaterialTheme.colorScheme.primary,
                modifier = Modifier.padding(vertical = 8.dp)
            )
        }

        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column {
                    ListItem(
                        headlineContent = { Text("API Configuration") },
                        supportingContent = {
                            Text(
                                text = "Current: ${settingsState.currentBaseUrl}",
                                style = MaterialTheme.typography.bodySmall
                            )
                        },
                        leadingContent = {
                            Icon(Icons.Default.Api, contentDescription = null)
                        },
                        trailingContent = {
                            Icon(
                                if (showDevSettings) Icons.Default.ExpandLess else Icons.Default.ExpandMore,
                                contentDescription = null
                            )
                        },
                        modifier = Modifier.clickable { showDevSettings = !showDevSettings }
                    )

                    if (showDevSettings) {
                        HorizontalDivider()
                        Column(
                            modifier = Modifier.padding(16.dp),
                            verticalArrangement = Arrangement.spacedBy(12.dp)
                        ) {
                            OutlinedTextField(
                                value = settingsState.customBaseUrl,
                                onValueChange = { settingsViewModel.updateCustomBaseUrl(it) },
                                label = { Text("Custom API URL") },
                                placeholder = { Text(BuildConfig.BASE_URL) },
                                modifier = Modifier.fillMaxWidth(),
                                singleLine = true
                            )

                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                OutlinedButton(
                                    onClick = { settingsViewModel.resetToDefaults() },
                                    modifier = Modifier.weight(1f)
                                ) {
                                    Text("Reset")
                                }
                                Button(
                                    onClick = { settingsViewModel.saveSettings() },
                                    modifier = Modifier.weight(1f)
                                ) {
                                    Text("Save")
                                }
                            }

                            Text(
                                text = "Note: App restart may be required for changes to take effect",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }
                }
            }
        }

        // App Info Section
        item {
            Spacer(modifier = Modifier.height(16.dp))
            Text(
                text = "About",
                style = MaterialTheme.typography.titleSmall,
                color = MaterialTheme.colorScheme.primary,
                modifier = Modifier.padding(vertical = 8.dp)
            )
        }

        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                ListItem(
                    headlineContent = { Text("Version") },
                    supportingContent = { Text(BuildConfig.VERSION_NAME) },
                    leadingContent = {
                        Icon(Icons.Default.Info, contentDescription = null)
                    }
                )
            }
        }
    }
}

// =====================================================
// Shared Components
// =====================================================

@Composable
private fun StatusChip(status: JobCardStatus) {
    val (color, text) = when (status) {
        JobCardStatus.UPLOADING, JobCardStatus.DRAFT -> Color.Gray to "Draft"
        JobCardStatus.PROCESSING, JobCardStatus.AI_PROCESSING -> Color(0xFFFFA000) to "Processing"
        JobCardStatus.REVIEW, JobCardStatus.DEALER_REVIEW -> Color(0xFF2196F3) to "Review"
        JobCardStatus.APPROVED, JobCardStatus.COMPLETED -> Color(0xFF4CAF50) to "Completed"
        JobCardStatus.REJECTED, JobCardStatus.CANCELLED -> Color(0xFFF44336) to "Cancelled"
        JobCardStatus.REOPENED -> Color(0xFF9C27B0) to "Reopened"
        JobCardStatus.CUSTOMER_SUBMITTED, JobCardStatus.READY_FOR_AI -> Color(0xFF03A9F4) to "Submitted"
        JobCardStatus.READY_FOR_INSPECTION, JobCardStatus.INSPECTION_IN_PROGRESS -> Color(0xFFFF9800) to "Inspection"
        JobCardStatus.QUOTE_READY, JobCardStatus.AWAITING_APPROVAL -> Color(0xFF9C27B0) to "Quote Ready"
        JobCardStatus.WORK_IN_PROGRESS -> Color(0xFF00BCD4) to "In Progress"
        JobCardStatus.WORK_COMPLETED, JobCardStatus.READY_FOR_DELIVERY -> Color(0xFF4CAF50) to "Ready"
        JobCardStatus.DELIVERED -> Color(0xFF4CAF50) to "Delivered"
    }

    Surface(
        color = color.copy(alpha = 0.1f),
        shape = RoundedCornerShape(16.dp)
    ) {
        Text(
            text = text,
            style = MaterialTheme.typography.labelSmall,
            color = color,
            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
        )
    }
}

@Composable
private fun ErrorCard(error: String) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.errorContainer
        )
    ) {
        Row(
            modifier = Modifier.padding(16.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = Icons.Default.Error,
                contentDescription = null,
                tint = MaterialTheme.colorScheme.error
            )
            Spacer(modifier = Modifier.width(8.dp))
            Text(
                text = error,
                color = MaterialTheme.colorScheme.onErrorContainer
            )
        }
    }
}

@Composable
private fun EmptyStateCard(
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    title: String,
    subtitle: String
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surfaceVariant
        )
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(32.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                modifier = Modifier.size(48.dp),
                tint = MaterialTheme.colorScheme.outline
            )
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = title,
                style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.outline
            )
            Text(
                text = subtitle,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.outline,
                textAlign = TextAlign.Center
            )
        }
    }
}
