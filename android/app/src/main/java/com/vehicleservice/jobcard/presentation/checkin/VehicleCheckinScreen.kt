package com.vehicleservice.jobcard.presentation.checkin

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.vehicleservice.jobcard.domain.model.BodyMark
import com.vehicleservice.jobcard.presentation.checkin.components.*

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun VehicleCheckinScreen(
    onNavigateBack: () -> Unit,
    viewModel: VehicleCheckinViewModel = hiltViewModel()
) {
    val state by viewModel.state.collectAsState()
    val scrollState = rememberScrollState()

    // Bottom sheet state for damage mark editing
    var showDamageSheet by remember { mutableStateOf(false) }
    var editingMark by remember { mutableStateOf<BodyMark?>(null) }
    var pendingView by remember { mutableStateOf("top") }
    var pendingX by remember { mutableStateOf(0.5f) }
    var pendingY by remember { mutableStateOf(0.5f) }
    var selectedDiagramView by remember { mutableStateOf(DiagramView.TOP) }

    // Photo picker
    val photoPickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.GetContent()
    ) { uri: Uri? ->
        uri?.let { viewModel.addPhotoUri(it) }
    }

    // Navigate back on success
    LaunchedEffect(state.submitSuccess) {
        if (state.submitSuccess) {
            onNavigateBack()
        }
    }

    // Snackbar for errors
    val snackbarHostState = remember { SnackbarHostState() }
    LaunchedEffect(state.analyzeError, state.submitError) {
        val error = state.analyzeError ?: state.submitError
        if (error != null) {
            snackbarHostState.showSnackbar(error)
            viewModel.clearError()
        }
    }

    Scaffold(
        snackbarHost = { SnackbarHost(snackbarHostState) },
        topBar = {
            TopAppBar(
                title = { Text("Vehicle Check-In") },
                navigationIcon = {
                    IconButton(onClick = onNavigateBack) {
                        Icon(Icons.Default.ArrowBack, contentDescription = "Back")
                    }
                }
            )
        },
        bottomBar = {
            Surface(
                tonalElevation = 3.dp,
                shadowElevation = 8.dp
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(16.dp),
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    OutlinedButton(
                        onClick = onNavigateBack,
                        modifier = Modifier.weight(1f)
                    ) {
                        Text("Cancel")
                    }
                    Button(
                        onClick = { viewModel.submitCheckin() },
                        modifier = Modifier.weight(1f),
                        enabled = state.fuelLevel != null && !state.isSubmitting
                    ) {
                        if (state.isSubmitting) {
                            CircularProgressIndicator(
                                modifier = Modifier.size(20.dp),
                                strokeWidth = 2.dp
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                        }
                        Text("Submit Check-In")
                    }
                }
            }
        }
    ) { paddingValues ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(paddingValues)
                .verticalScroll(scrollState)
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(20.dp)
        ) {
            // 1. Fuel Level
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(16.dp)) {
                    FuelLevelSelector(
                        selectedLevel = state.fuelLevel,
                        onLevelSelected = { viewModel.setFuelLevel(it) }
                    )
                }
            }

            // 2. Photos & AI Analysis
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text("Vehicle Photos", style = MaterialTheme.typography.titleMedium)
                    Spacer(modifier = Modifier.height(8.dp))

                    // Photo count
                    if (state.photoUris.isNotEmpty()) {
                        Text(
                            "${state.photoUris.size} photo(s) added",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.primary
                        )
                        Spacer(modifier = Modifier.height(8.dp))
                    }

                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(
                            onClick = { photoPickerLauncher.launch("image/*") }
                        ) {
                            Icon(Icons.Default.AddAPhoto, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(modifier = Modifier.width(4.dp))
                            Text("Add Photo")
                        }

                        if (state.photoFiles.isNotEmpty()) {
                            Button(
                                onClick = { viewModel.analyzePhotos() },
                                enabled = !state.isAnalyzingPhotos
                            ) {
                                if (state.isAnalyzingPhotos) {
                                    CircularProgressIndicator(
                                        modifier = Modifier.size(18.dp),
                                        strokeWidth = 2.dp
                                    )
                                    Spacer(modifier = Modifier.width(6.dp))
                                    Text("Analyzing...")
                                } else {
                                    Icon(Icons.Default.AutoAwesome, contentDescription = null, modifier = Modifier.size(18.dp))
                                    Spacer(modifier = Modifier.width(4.dp))
                                    Text("Analyze with AI")
                                }
                            }
                        }
                    }

                    // AI condition summary
                    if (state.conditionSummary != null) {
                        Spacer(modifier = Modifier.height(12.dp))
                        Card(
                            colors = CardDefaults.cardColors(
                                containerColor = MaterialTheme.colorScheme.primaryContainer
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
                                    Spacer(modifier = Modifier.width(6.dp))
                                    Text(
                                        "AI Condition Summary",
                                        style = MaterialTheme.typography.labelLarge,
                                        color = MaterialTheme.colorScheme.primary
                                    )
                                }
                                Spacer(modifier = Modifier.height(4.dp))
                                Text(
                                    state.conditionSummary!!,
                                    style = MaterialTheme.typography.bodyMedium
                                )
                            }
                        }
                    }
                }
            }

            // 3. Body Diagram
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Body Condition Diagram", style = MaterialTheme.typography.titleMedium)
                        if (state.bodyMarks.isNotEmpty()) {
                            Badge { Text("${state.bodyMarks.size}") }
                        }
                    }
                    Spacer(modifier = Modifier.height(8.dp))

                    BodyDiagramView(
                        marks = state.bodyMarks,
                        selectedView = selectedDiagramView,
                        onViewChanged = { selectedDiagramView = it },
                        onTapToAdd = { view, x, y ->
                            pendingView = when (view) {
                                DiagramView.TOP -> "top"
                                DiagramView.LEFT_SIDE -> "left_side"
                                DiagramView.RIGHT_SIDE -> "right_side"
                            }
                            pendingX = x
                            pendingY = y
                            editingMark = null
                            showDamageSheet = true
                        },
                        onMarkClicked = { mark ->
                            editingMark = mark
                            showDamageSheet = true
                        },
                        isEditable = true
                    )
                }
            }

            // 4. Condition Notes
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text("Condition Notes", style = MaterialTheme.typography.titleMedium)
                    Spacer(modifier = Modifier.height(8.dp))

                    OutlinedTextField(
                        value = state.exteriorNotes,
                        onValueChange = { viewModel.setExteriorNotes(it) },
                        label = { Text("Exterior Notes") },
                        modifier = Modifier.fillMaxWidth(),
                        minLines = 2,
                        maxLines = 4
                    )

                    Spacer(modifier = Modifier.height(8.dp))

                    OutlinedTextField(
                        value = state.interiorNotes,
                        onValueChange = { viewModel.setInteriorNotes(it) },
                        label = { Text("Interior Notes") },
                        modifier = Modifier.fillMaxWidth(),
                        minLines = 2,
                        maxLines = 4
                    )

                    Spacer(modifier = Modifier.height(8.dp))

                    OutlinedTextField(
                        value = state.comments,
                        onValueChange = { viewModel.setComments(it) },
                        label = { Text("Additional Comments") },
                        modifier = Modifier.fillMaxWidth(),
                        minLines = 2,
                        maxLines = 4
                    )
                }
            }
        }
    }

    // Damage mark bottom sheet
    if (showDamageSheet) {
        DamageMarkSheet(
            existingMark = editingMark,
            defaultView = pendingView,
            defaultX = pendingX,
            defaultY = pendingY,
            onSave = { data ->
                if (editingMark != null) {
                    viewModel.updateMark(editingMark!!, data)
                } else {
                    viewModel.addMark(data)
                }
                showDamageSheet = false
                editingMark = null
            },
            onDelete = if (editingMark != null) {
                {
                    viewModel.deleteMark(editingMark!!)
                    showDamageSheet = false
                    editingMark = null
                }
            } else null,
            onDismiss = {
                showDamageSheet = false
                editingMark = null
            }
        )
    }
}
