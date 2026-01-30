package com.vehicleservice.jobcard.presentation.dealer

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
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.domain.model.JobCard
import com.vehicleservice.jobcard.domain.model.JobCardStatus
import com.vehicleservice.jobcard.presentation.auth.AuthViewModel

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DealerDashboardScreen(
    authViewModel: AuthViewModel = hiltViewModel(),
    viewModel: DealerDashboardViewModel = hiltViewModel(),
    onNavigateToJobCard: (String) -> Unit,
    onNavigateToAssignTechnician: (String) -> Unit,
    onLogout: () -> Unit
) {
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

    // Error snackbar
    state.error?.let { error ->
        LaunchedEffect(error) {
            // Auto-clear after showing
            kotlinx.coroutines.delay(3000)
            viewModel.clearError()
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Service Dashboard") },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    titleContentColor = MaterialTheme.colorScheme.onPrimary
                ),
                actions = {
                    IconButton(onClick = { viewModel.refresh() }) {
                        Icon(
                            Icons.Default.Refresh,
                            contentDescription = "Refresh",
                            tint = MaterialTheme.colorScheme.onPrimary
                        )
                    }
                    IconButton(onClick = { showLogoutDialog = true }) {
                        Icon(
                            Icons.AutoMirrored.Filled.Logout,
                            contentDescription = "Logout",
                            tint = MaterialTheme.colorScheme.onPrimary
                        )
                    }
                }
            )
        }
    ) { paddingValues ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(paddingValues)
        ) {
            // Tab Row
            DealerTabRow(
                selectedTab = state.selectedTab,
                onTabSelected = { viewModel.selectTab(it) },
                tabCounts = mapOf(
                    DealerTab.NEW to state.newJobs.size,
                    DealerTab.READY to state.readyJobs.size,
                    DealerTab.INSPECTION to state.inspectionJobs.size,
                    DealerTab.WORK_QUEUE to state.workQueueJobs.size
                )
            )

            // Error banner
            state.error?.let { error ->
                Card(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp, vertical = 8.dp),
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.errorContainer
                    )
                ) {
                    Row(
                        modifier = Modifier.padding(12.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(
                            Icons.Default.Error,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.error
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            text = error,
                            color = MaterialTheme.colorScheme.onErrorContainer,
                            modifier = Modifier.weight(1f)
                        )
                        IconButton(onClick = { viewModel.clearError() }) {
                            Icon(Icons.Default.Close, contentDescription = "Dismiss")
                        }
                    }
                }
            }

            // Content based on selected tab
            when (state.selectedTab) {
                DealerTab.NEW -> NewJobsContent(
                    jobs = state.newJobs,
                    isLoading = state.isLoading,
                    isProcessingAI = state.isProcessingAI,
                    processingJobId = state.aiProcessingJobId,
                    onProcessWithAI = { viewModel.processWithAI(it) },
                    onViewDetails = onNavigateToJobCard
                )
                DealerTab.READY -> ReadyJobsContent(
                    jobs = state.readyJobs,
                    isLoading = state.isLoading,
                    onAssignTechnician = onNavigateToAssignTechnician,
                    onViewDetails = onNavigateToJobCard
                )
                DealerTab.INSPECTION -> InspectionJobsContent(
                    jobs = state.inspectionJobs,
                    isLoading = state.isLoading,
                    onViewDetails = onNavigateToJobCard
                )
                DealerTab.WORK_QUEUE -> WorkQueueContent(
                    jobs = state.workQueueJobs,
                    isLoading = state.isLoading,
                    onViewDetails = onNavigateToJobCard
                )
            }
        }
    }
}

@Composable
private fun DealerTabRow(
    selectedTab: DealerTab,
    onTabSelected: (DealerTab) -> Unit,
    tabCounts: Map<DealerTab, Int>
) {
    ScrollableTabRow(
        selectedTabIndex = selectedTab.ordinal,
        edgePadding = 8.dp
    ) {
        DealerTab.values().forEach { tab ->
            val count = tabCounts[tab] ?: 0
            Tab(
                selected = selectedTab == tab,
                onClick = { onTabSelected(tab) },
                text = {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Text(
                            text = when (tab) {
                                DealerTab.NEW -> "New"
                                DealerTab.READY -> "Ready"
                                DealerTab.INSPECTION -> "Inspection"
                                DealerTab.WORK_QUEUE -> "Work Queue"
                            }
                        )
                        if (count > 0) {
                            Badge(
                                containerColor = if (selectedTab == tab)
                                    MaterialTheme.colorScheme.primary
                                else
                                    MaterialTheme.colorScheme.surfaceVariant
                            ) {
                                Text(count.toString())
                            }
                        }
                    }
                },
                icon = {
                    Icon(
                        imageVector = when (tab) {
                            DealerTab.NEW -> Icons.Default.FiberNew
                            DealerTab.READY -> Icons.Default.AssignmentTurnedIn
                            DealerTab.INSPECTION -> Icons.Default.Search
                            DealerTab.WORK_QUEUE -> Icons.Default.Build
                        },
                        contentDescription = null
                    )
                }
            )
        }
    }
}

@Composable
private fun NewJobsContent(
    jobs: List<JobCard>,
    isLoading: Boolean,
    isProcessingAI: Boolean,
    processingJobId: String?,
    onProcessWithAI: (String) -> Unit,
    onViewDetails: (String) -> Unit
) {
    JobListContent(
        jobs = jobs,
        isLoading = isLoading,
        emptyIcon = Icons.Default.Inbox,
        emptyTitle = "No new jobs",
        emptyMessage = "Customer-submitted jobs will appear here"
    ) { jobCard ->
        NewJobCardItem(
            jobCard = jobCard,
            isProcessing = isProcessingAI && processingJobId == jobCard.id,
            onProcessWithAI = { onProcessWithAI(jobCard.id) },
            onClick = { onViewDetails(jobCard.id) }
        )
    }
}

@Composable
private fun ReadyJobsContent(
    jobs: List<JobCard>,
    isLoading: Boolean,
    onAssignTechnician: (String) -> Unit,
    onViewDetails: (String) -> Unit
) {
    JobListContent(
        jobs = jobs,
        isLoading = isLoading,
        emptyIcon = Icons.Default.AssignmentTurnedIn,
        emptyTitle = "No jobs ready",
        emptyMessage = "AI-processed jobs ready for technician assignment will appear here"
    ) { jobCard ->
        ReadyJobCardItem(
            jobCard = jobCard,
            onAssignTechnician = { onAssignTechnician(jobCard.id) },
            onClick = { onViewDetails(jobCard.id) }
        )
    }
}

@Composable
private fun InspectionJobsContent(
    jobs: List<JobCard>,
    isLoading: Boolean,
    onViewDetails: (String) -> Unit
) {
    JobListContent(
        jobs = jobs,
        isLoading = isLoading,
        emptyIcon = Icons.Default.Search,
        emptyTitle = "No inspections in progress",
        emptyMessage = "Jobs being inspected by technicians will appear here"
    ) { jobCard ->
        InspectionJobCardItem(
            jobCard = jobCard,
            onClick = { onViewDetails(jobCard.id) }
        )
    }
}

@Composable
private fun WorkQueueContent(
    jobs: List<JobCard>,
    isLoading: Boolean,
    onViewDetails: (String) -> Unit
) {
    JobListContent(
        jobs = jobs,
        isLoading = isLoading,
        emptyIcon = Icons.Default.Build,
        emptyTitle = "No jobs in work queue",
        emptyMessage = "Approved jobs in progress will appear here"
    ) { jobCard ->
        WorkQueueJobCardItem(
            jobCard = jobCard,
            onClick = { onViewDetails(jobCard.id) }
        )
    }
}

@Composable
private fun <T> JobListContent(
    jobs: List<T>,
    isLoading: Boolean,
    emptyIcon: ImageVector,
    emptyTitle: String,
    emptyMessage: String,
    itemContent: @Composable (T) -> Unit
) {
    if (isLoading && jobs.isEmpty()) {
        Box(
            modifier = Modifier.fillMaxSize(),
            contentAlignment = Alignment.Center
        ) {
            CircularProgressIndicator()
        }
    } else if (jobs.isEmpty()) {
        Box(
            modifier = Modifier.fillMaxSize(),
            contentAlignment = Alignment.Center
        ) {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                modifier = Modifier.padding(32.dp)
            ) {
                Icon(
                    imageVector = emptyIcon,
                    contentDescription = null,
                    modifier = Modifier.size(64.dp),
                    tint = MaterialTheme.colorScheme.outline
                )
                Spacer(modifier = Modifier.height(16.dp))
                Text(
                    text = emptyTitle,
                    style = MaterialTheme.typography.titleMedium,
                    color = MaterialTheme.colorScheme.outline
                )
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = emptyMessage,
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.outline,
                    textAlign = TextAlign.Center
                )
            }
        }
    } else {
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            items(jobs) { job ->
                itemContent(job)
            }
        }
    }
}

@Composable
private fun NewJobCardItem(
    jobCard: JobCard,
    isProcessing: Boolean,
    onProcessWithAI: () -> Unit,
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
            // Header
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(
                        Icons.Default.DirectionsCar,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Column {
                        Text(
                            text = jobCard.vehicle?.registrationNumber ?: "No Vehicle",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold
                        )
                        Text(
                            text = "${jobCard.vehicle?.make ?: ""} ${jobCard.vehicle?.model ?: ""}".trim().ifEmpty { "Unknown" },
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
                StatusChip(
                    label = "New",
                    color = Color(0xFF9C27B0)
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            // Customer complaint (raw)
            jobCard.transcript?.let { transcript ->
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.surfaceVariant
                    )
                ) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Text(
                            text = "Customer's Problem:",
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.primary
                        )
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(
                            text = "\"$transcript\"",
                            style = MaterialTheme.typography.bodyMedium,
                            maxLines = 3,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(12.dp))

            // Process with AI button
            Button(
                onClick = onProcessWithAI,
                enabled = !isProcessing,
                modifier = Modifier.fillMaxWidth()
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
                    Icon(Icons.Default.AutoAwesome, contentDescription = null)
                    Spacer(modifier = Modifier.width(8.dp))
                    Text("Process with AI")
                }
            }
        }
    }
}

@Composable
private fun ReadyJobCardItem(
    jobCard: JobCard,
    onAssignTechnician: () -> Unit,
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
            // Header
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(
                        Icons.Default.DirectionsCar,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Column {
                        Text(
                            text = jobCard.vehicle?.registrationNumber ?: "No Vehicle",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold
                        )
                        Text(
                            text = "${jobCard.vehicle?.make ?: ""} ${jobCard.vehicle?.model ?: ""}".trim().ifEmpty { "Unknown" },
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
                StatusChip(
                    label = "AI Processed",
                    color = Color(0xFF2196F3)
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            // AI Summary
            jobCard.aiSummary?.let { summary ->
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.5f)
                    )
                ) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(
                                Icons.Default.AutoAwesome,
                                contentDescription = null,
                                modifier = Modifier.size(16.dp),
                                tint = MaterialTheme.colorScheme.primary
                            )
                            Spacer(modifier = Modifier.width(4.dp))
                            Text(
                                text = "AI Analysis:",
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.primary
                            )
                        }
                        Spacer(modifier = Modifier.height(4.dp))
                        Text(
                            text = summary,
                            style = MaterialTheme.typography.bodyMedium,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
            }

            // Issues count
            if (jobCard.issues.isNotEmpty()) {
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = "${jobCard.issues.size} issue${if (jobCard.issues.size > 1) "s" else ""} identified",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.primary
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            // Assign Technician button
            OutlinedButton(
                onClick = onAssignTechnician,
                modifier = Modifier.fillMaxWidth()
            ) {
                Icon(Icons.Default.PersonAdd, contentDescription = null)
                Spacer(modifier = Modifier.width(8.dp))
                Text("Assign Technician")
            }
        }
    }
}

@Composable
private fun InspectionJobCardItem(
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
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(
                        Icons.Default.DirectionsCar,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Column {
                        Text(
                            text = jobCard.vehicle?.registrationNumber ?: "No Vehicle",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold
                        )
                        Text(
                            text = "${jobCard.vehicle?.make ?: ""} ${jobCard.vehicle?.model ?: ""}".trim().ifEmpty { "Unknown" },
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
                StatusChip(
                    label = "Inspecting",
                    color = Color(0xFFFFA000)
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            // Technician info
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(
                    Icons.Default.Engineering,
                    contentDescription = null,
                    modifier = Modifier.size(16.dp),
                    tint = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Spacer(modifier = Modifier.width(4.dp))
                Text(
                    text = "Technician: ${jobCard.advisorName ?: "Assigned"}",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }

            // Issues count
            if (jobCard.issues.isNotEmpty()) {
                Spacer(modifier = Modifier.height(4.dp))
                Text(
                    text = "${jobCard.issues.size} item${if (jobCard.issues.size > 1) "s" else ""} to inspect",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.primary
                )
            }
        }
    }
}

@Composable
private fun WorkQueueJobCardItem(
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
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(
                        Icons.Default.DirectionsCar,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Column {
                        Text(
                            text = jobCard.vehicle?.registrationNumber ?: "No Vehicle",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.SemiBold
                        )
                        Text(
                            text = "${jobCard.vehicle?.make ?: ""} ${jobCard.vehicle?.model ?: ""}".trim().ifEmpty { "Unknown" },
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
                StatusChip(
                    label = "In Progress",
                    color = Color(0xFF4CAF50)
                )
            }

            Spacer(modifier = Modifier.height(12.dp))

            // Estimated cost
            jobCard.totalEstimatedCost?.let { cost ->
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Text(
                        text = "Approved Amount",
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

            // Labor hours
            jobCard.totalEstimatedLaborHours?.let { hours ->
                Spacer(modifier = Modifier.height(4.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Text(
                        text = "Est. Time",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                    Text(
                        text = "${hours}h",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
            }
        }
    }
}

@Composable
private fun StatusChip(
    label: String,
    color: Color
) {
    Surface(
        shape = RoundedCornerShape(16.dp),
        color = color.copy(alpha = 0.1f)
    ) {
        Text(
            text = label,
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 4.dp),
            style = MaterialTheme.typography.labelMedium,
            color = color
        )
    }
}
