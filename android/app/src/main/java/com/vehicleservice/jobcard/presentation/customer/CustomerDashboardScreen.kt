package com.vehicleservice.jobcard.presentation.customer

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.model.JobCardStatus
import com.vehicleservice.jobcard.presentation.auth.AuthViewModel

enum class CustomerTab {
    HOME, MY_JOBS, SETTINGS
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CustomerDashboardScreen(
    authViewModel: AuthViewModel = hiltViewModel(),
    viewModel: CustomerDashboardViewModel = hiltViewModel(),
    onNavigateToReportIssue: () -> Unit,
    onNavigateToJobCard: (String) -> Unit,
    onNavigateToQuoteApproval: (String) -> Unit,
    onLogout: () -> Unit
) {
    var selectedTab by remember { mutableStateOf(CustomerTab.HOME) }
    val state by viewModel.state.collectAsState()
    var showLogoutDialog by remember { mutableStateOf(false) }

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
                        when (selectedTab) {
                            CustomerTab.HOME -> "Vehicle Service"
                            CustomerTab.MY_JOBS -> "My Service Jobs"
                            CustomerTab.SETTINGS -> "Settings"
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
                    selected = selectedTab == CustomerTab.HOME,
                    onClick = { selectedTab = CustomerTab.HOME },
                    icon = { Icon(Icons.Default.Home, contentDescription = "Home") },
                    label = { Text("Home") }
                )
                NavigationBarItem(
                    selected = selectedTab == CustomerTab.MY_JOBS,
                    onClick = { selectedTab = CustomerTab.MY_JOBS },
                    icon = { Icon(Icons.Default.DirectionsCar, contentDescription = "My Jobs") },
                    label = { Text("My Jobs") }
                )
                NavigationBarItem(
                    selected = selectedTab == CustomerTab.SETTINGS,
                    onClick = { selectedTab = CustomerTab.SETTINGS },
                    icon = { Icon(Icons.Default.Settings, contentDescription = "Settings") },
                    label = { Text("Settings") }
                )
            }
        },
        floatingActionButton = {
            // No FAB - Home tab has the Report Issue card instead
        }
    ) { paddingValues ->
        when (selectedTab) {
            CustomerTab.HOME -> CustomerHomeContent(
                modifier = Modifier.padding(paddingValues),
                state = state,
                onNavigateToReportIssue = onNavigateToReportIssue,
                onNavigateToJobCard = onNavigateToJobCard,
                onNavigateToQuoteApproval = onNavigateToQuoteApproval
            )
            CustomerTab.MY_JOBS -> CustomerJobsContent(
                modifier = Modifier.padding(paddingValues),
                state = state,
                onNavigateToJobCard = onNavigateToJobCard,
                onNavigateToQuoteApproval = onNavigateToQuoteApproval,
                onRefresh = { viewModel.refresh() }
            )
            CustomerTab.SETTINGS -> CustomerSettingsContent(
                modifier = Modifier.padding(paddingValues),
                onLogoutClick = { showLogoutDialog = true }
            )
        }
    }
}

@Composable
private fun CustomerHomeContent(
    modifier: Modifier = Modifier,
    state: CustomerDashboardState,
    onNavigateToReportIssue: () -> Unit,
    onNavigateToJobCard: (String) -> Unit,
    onNavigateToQuoteApproval: (String) -> Unit
) {
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // Welcome message
        item {
            Text(
                text = "Welcome!",
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.Bold
            )
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = "How can we help you today?",
                style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }

        // Report New Issue Card (prominent)
        item {
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable(onClick = onNavigateToReportIssue),
                colors = CardDefaults.cardColors(
                    containerColor = MaterialTheme.colorScheme.primaryContainer
                ),
                shape = RoundedCornerShape(16.dp)
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(20.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        modifier = Modifier
                            .size(56.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = MaterialTheme.colorScheme.primary
                        ) {
                            Icon(
                                imageVector = Icons.Default.Mic,
                                contentDescription = null,
                                modifier = Modifier
                                    .padding(12.dp)
                                    .size(32.dp),
                                tint = MaterialTheme.colorScheme.onPrimary
                            )
                        }
                    }
                    Spacer(modifier = Modifier.width(16.dp))
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = "Report New Issue",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold
                        )
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(
                            text = "Describe your vehicle problem using voice. You can also add photos or videos.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onPrimaryContainer.copy(alpha = 0.8f)
                        )
                    }
                    Icon(
                        imageVector = Icons.Default.ChevronRight,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.onPrimaryContainer
                    )
                }
            }
        }

        // Quick Stats
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                val pendingQuotes = state.jobCards.count { it.status == JobCardStatus.REVIEW }
                val inProgress = state.jobCards.count {
                    it.status == JobCardStatus.PROCESSING || it.status == JobCardStatus.APPROVED
                }

                QuickStatCard(
                    modifier = Modifier.weight(1f),
                    icon = Icons.Default.RateReview,
                    label = "Pending Quotes",
                    count = pendingQuotes,
                    color = Color(0xFF2196F3)
                )
                QuickStatCard(
                    modifier = Modifier.weight(1f),
                    icon = Icons.Default.Build,
                    label = "In Progress",
                    count = inProgress,
                    color = Color(0xFFFFA000)
                )
            }
        }

        // Recent History Header
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "Recent History",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.SemiBold
                )
                if (state.isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(16.dp),
                        strokeWidth = 2.dp
                    )
                }
            }
        }

        // Recent job cards (show last 3)
        val recentJobs = state.jobCards.take(3)
        if (recentJobs.isEmpty() && !state.isLoading) {
            item {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.surfaceVariant
                    )
                ) {
                    Column(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(24.dp),
                        horizontalAlignment = Alignment.CenterHorizontally
                    ) {
                        Icon(
                            imageVector = Icons.Default.History,
                            contentDescription = null,
                            modifier = Modifier.size(48.dp),
                            tint = MaterialTheme.colorScheme.outline
                        )
                        Spacer(modifier = Modifier.height(12.dp))
                        Text(
                            text = "No service history yet",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.outline,
                            textAlign = TextAlign.Center
                        )
                    }
                }
            }
        } else {
            items(recentJobs) { jobCard ->
                RecentJobCardItem(
                    jobCard = jobCard,
                    onClick = {
                        if (jobCard.status == JobCardStatus.REVIEW) {
                            onNavigateToQuoteApproval(jobCard.id)
                        } else {
                            onNavigateToJobCard(jobCard.id)
                        }
                    }
                )
            }
        }
    }
}

@Composable
private fun QuickStatCard(
    modifier: Modifier = Modifier,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    label: String,
    count: Int,
    color: Color
) {
    Card(
        modifier = modifier,
        colors = CardDefaults.cardColors(
            containerColor = color.copy(alpha = 0.1f)
        )
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = color,
                modifier = Modifier.size(28.dp)
            )
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = count.toString(),
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.Bold,
                color = color
            )
            Text(
                text = label,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                textAlign = TextAlign.Center
            )
        }
    }
}

@Composable
private fun RecentJobCardItem(
    jobCard: JobCard,
    onClick: () -> Unit
) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick),
        shape = RoundedCornerShape(12.dp)
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = Icons.Default.DirectionsCar,
                contentDescription = null,
                tint = MaterialTheme.colorScheme.primary,
                modifier = Modifier.size(32.dp)
            )
            Spacer(modifier = Modifier.width(12.dp))
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = jobCard.vehicle?.registrationNumber ?: "No Vehicle",
                    style = MaterialTheme.typography.titleSmall,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = jobCard.createdAt.take(10),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
            JobCardStatusBadge(status = jobCard.status)
        }
    }
}

@Composable
private fun CustomerJobsContent(
    modifier: Modifier = Modifier,
    state: CustomerDashboardState,
    onNavigateToJobCard: (String) -> Unit,
    onNavigateToQuoteApproval: (String) -> Unit,
    onRefresh: () -> Unit
) {
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        // Header with refresh
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "My Service Requests",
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
                        Icon(
                            imageVector = Icons.Default.Refresh,
                            contentDescription = "Refresh"
                        )
                    }
                }
            }
        }

        // Error state
        if (state.error != null) {
            item {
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
                            text = state.error,
                            color = MaterialTheme.colorScheme.onErrorContainer
                        )
                    }
                }
            }
        }

        // Empty state
        if (state.jobCards.isEmpty() && !state.isLoading) {
            item {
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
                            imageVector = Icons.Default.DirectionsCar,
                            contentDescription = null,
                            modifier = Modifier.size(64.dp),
                            tint = MaterialTheme.colorScheme.outline
                        )
                        Spacer(modifier = Modifier.height(16.dp))
                        Text(
                            text = "No service requests yet",
                            style = MaterialTheme.typography.titleMedium,
                            color = MaterialTheme.colorScheme.outline
                        )
                        Spacer(modifier = Modifier.height(8.dp))
                        Text(
                            text = "Tap the 'Report Issue' button to describe your vehicle problem using voice",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.outline,
                            textAlign = TextAlign.Center
                        )
                    }
                }
            }
        } else {
            items(state.jobCards) { jobCard ->
                CustomerJobCardItem(
                    jobCard = jobCard,
                    onClick = {
                        // If quote is ready, navigate to approval screen
                        if (jobCard.status == JobCardStatus.REVIEW) {
                            onNavigateToQuoteApproval(jobCard.id)
                        } else {
                            onNavigateToJobCard(jobCard.id)
                        }
                    }
                )
            }
        }
    }
}

@Composable
private fun CustomerJobCardItem(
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
            // Vehicle info and status
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(
                        imageVector = Icons.Default.DirectionsCar,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        text = jobCard.vehicle?.registrationNumber ?: "No Vehicle",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.SemiBold
                    )
                }
                JobCardStatusBadge(status = jobCard.status)
            }

            Spacer(modifier = Modifier.height(12.dp))

            // Status timeline
            StatusTimeline(status = jobCard.status)

            Spacer(modifier = Modifier.height(12.dp))

            // Cost if available
            jobCard.totalEstimatedCost?.let { cost ->
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "Estimated Cost",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                    Text(
                        text = "Rs. ${cost.toInt()}",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.primary
                    )
                }
            }

            // Action hint for quote approval
            if (jobCard.status == JobCardStatus.REVIEW) {
                Spacer(modifier = Modifier.height(8.dp))
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.primaryContainer
                    )
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(12.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(
                            imageVector = Icons.Default.TouchApp,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.primary
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            text = "Tap to review and approve quote",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onPrimaryContainer
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun JobCardStatusBadge(status: JobCardStatus) {
    val (color, icon, label) = when (status) {
        JobCardStatus.UPLOADING -> Triple(Color(0xFF9E9E9E), Icons.Default.CloudUpload, "Uploading")
        JobCardStatus.PROCESSING, JobCardStatus.AI_PROCESSING -> Triple(Color(0xFFFFA000), Icons.Default.Sync, "Processing")
        JobCardStatus.REVIEW, JobCardStatus.DEALER_REVIEW -> Triple(Color(0xFF2196F3), Icons.Default.RateReview, "Review")
        JobCardStatus.APPROVED, JobCardStatus.COMPLETED -> Triple(Color(0xFF4CAF50), Icons.Default.CheckCircle, "Approved")
        JobCardStatus.REJECTED, JobCardStatus.CANCELLED -> Triple(Color(0xFFF44336), Icons.Default.Cancel, "Rejected")
        JobCardStatus.REOPENED -> Triple(Color(0xFF9C27B0), Icons.Default.Replay, "Reopened")
        JobCardStatus.CUSTOMER_SUBMITTED, JobCardStatus.READY_FOR_AI -> Triple(Color(0xFF03A9F4), Icons.Default.Person, "Submitted")
        JobCardStatus.READY_FOR_INSPECTION, JobCardStatus.INSPECTION_IN_PROGRESS -> Triple(Color(0xFFFF9800), Icons.Default.Build, "Inspection")
        JobCardStatus.QUOTE_READY, JobCardStatus.AWAITING_APPROVAL -> Triple(Color(0xFF9C27B0), Icons.Default.RequestQuote, "Quote Ready")
        JobCardStatus.WORK_IN_PROGRESS -> Triple(Color(0xFF00BCD4), Icons.Default.Engineering, "In Progress")
        JobCardStatus.WORK_COMPLETED, JobCardStatus.READY_FOR_DELIVERY -> Triple(Color(0xFF4CAF50), Icons.Default.CheckCircle, "Ready")
        JobCardStatus.DELIVERED -> Triple(Color(0xFF4CAF50), Icons.Default.LocalShipping, "Delivered")
        JobCardStatus.DRAFT -> Triple(Color(0xFF9E9E9E), Icons.Default.Edit, "Draft")
    }

    Surface(
        shape = RoundedCornerShape(16.dp),
        color = color.copy(alpha = 0.1f)
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                modifier = Modifier.size(16.dp),
                tint = color
            )
            Spacer(modifier = Modifier.width(4.dp))
            Text(
                text = label,
                style = MaterialTheme.typography.labelMedium,
                color = color
            )
        }
    }
}

@Composable
private fun StatusTimeline(status: JobCardStatus) {
    val steps = listOf(
        "Submitted" to (status.ordinal >= JobCardStatus.UPLOADING.ordinal),
        "Processing" to (status.ordinal >= JobCardStatus.PROCESSING.ordinal),
        "Quote Ready" to (status.ordinal >= JobCardStatus.REVIEW.ordinal),
        "Approved" to (status == JobCardStatus.APPROVED)
    )

    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        steps.forEachIndexed { index, (label, completed) ->
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                modifier = Modifier.weight(1f)
            ) {
                Box(
                    modifier = Modifier.size(24.dp),
                    contentAlignment = Alignment.Center
                ) {
                    if (completed) {
                        Icon(
                            imageVector = Icons.Default.CheckCircle,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.primary,
                            modifier = Modifier.size(20.dp)
                        )
                    } else {
                        Icon(
                            imageVector = Icons.Default.Circle,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.outline.copy(alpha = 0.5f),
                            modifier = Modifier.size(16.dp)
                        )
                    }
                }
                Spacer(modifier = Modifier.height(4.dp))
                Text(
                    text = label,
                    style = MaterialTheme.typography.labelSmall,
                    color = if (completed) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outline,
                    textAlign = TextAlign.Center
                )
            }
        }
    }
}

@Composable
private fun CustomerSettingsContent(
    modifier: Modifier = Modifier,
    onLogoutClick: () -> Unit
) {
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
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
                            Icons.AutoMirrored.Filled.Logout,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.error
                        )
                    },
                    modifier = Modifier.clickable(onClick = onLogoutClick)
                )
            }
        }
    }
}
