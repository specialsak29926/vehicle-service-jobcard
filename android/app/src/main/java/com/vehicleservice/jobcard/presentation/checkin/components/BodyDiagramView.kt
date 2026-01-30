package com.vehicleservice.jobcard.presentation.checkin.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.vehicleservice.jobcard.domain.model.BodyMark

enum class DiagramView(val label: String) {
    TOP("Top View"),
    LEFT_SIDE("Left Side"),
    RIGHT_SIDE("Right Side")
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BodyDiagramView(
    marks: List<BodyMark>,
    selectedView: DiagramView,
    onViewChanged: (DiagramView) -> Unit,
    onTapToAdd: (DiagramView, Float, Float) -> Unit,
    onMarkClicked: (BodyMark) -> Unit,
    isEditable: Boolean = true,
    modifier: Modifier = Modifier
) {
    Column(modifier = modifier) {
        // View selector tabs
        TabRow(
            selectedTabIndex = DiagramView.entries.indexOf(selectedView)
        ) {
            DiagramView.entries.forEach { view ->
                val marksInView = marks.count { it.view == view.name.lowercase() }
                Tab(
                    selected = selectedView == view,
                    onClick = { onViewChanged(view) },
                    text = {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(4.dp)
                        ) {
                            Text(view.label, fontSize = 12.sp)
                            if (marksInView > 0) {
                                Badge { Text("$marksInView") }
                            }
                        }
                    }
                )
            }
        }

        Spacer(modifier = Modifier.height(8.dp))

        // Diagram canvas
        val viewKey = when (selectedView) {
            DiagramView.TOP -> "top"
            DiagramView.LEFT_SIDE -> "left_side"
            DiagramView.RIGHT_SIDE -> "right_side"
        }
        val visibleMarks = marks.filter { it.view == viewKey }

        Box(
            modifier = Modifier
                .fillMaxWidth()
                .aspectRatio(if (selectedView == DiagramView.TOP) 0.5f else 2.0f)
                .background(
                    MaterialTheme.colorScheme.surfaceVariant,
                    MaterialTheme.shapes.medium
                )
        ) {
            Canvas(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(16.dp)
                    .pointerInput(isEditable, selectedView) {
                        if (isEditable) {
                            detectTapGestures { offset ->
                                val normalizedX = offset.x / size.width
                                val normalizedY = offset.y / size.height

                                // Check if tap is near an existing mark
                                val nearbyMark = visibleMarks.find { mark ->
                                    val mx = (mark.x ?: 0f) * size.width
                                    val my = (mark.y ?: 0f) * size.height
                                    val dist = kotlin.math.sqrt(
                                        (offset.x - mx) * (offset.x - mx) +
                                                (offset.y - my) * (offset.y - my)
                                    )
                                    dist < 40f // Tap radius threshold
                                }

                                if (nearbyMark != null) {
                                    onMarkClicked(nearbyMark)
                                } else {
                                    onTapToAdd(selectedView, normalizedX, normalizedY)
                                }
                            }
                        }
                    }
            ) {
                when (selectedView) {
                    DiagramView.TOP -> drawTopView()
                    DiagramView.LEFT_SIDE -> drawSideView(isLeft = true)
                    DiagramView.RIGHT_SIDE -> drawSideView(isLeft = false)
                }

                // Draw damage marks
                visibleMarks.forEach { mark ->
                    drawDamageMark(mark)
                }
            }

            // Legend
            if (visibleMarks.isNotEmpty()) {
                Row(
                    modifier = Modifier
                        .align(Alignment.BottomStart)
                        .padding(8.dp),
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    LegendItem(color = Color(0xFFE53935), label = "Severe")
                    LegendItem(color = Color(0xFFFF9800), label = "Moderate")
                    LegendItem(color = Color(0xFFFFEB3B), label = "Minor")
                }
            }

            if (isEditable && visibleMarks.isEmpty()) {
                Text(
                    "Tap on the diagram to add damage marks",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.align(Alignment.BottomCenter).padding(8.dp)
                )
            }
        }
    }
}

@Composable
private fun LegendItem(color: Color, label: String) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Box(
            modifier = Modifier
                .size(10.dp)
                .background(color, CircleShape)
        )
        Text(label, style = MaterialTheme.typography.labelSmall)
    }
}

// =============================================================================
// Car Outline Drawing Functions
// =============================================================================

private fun DrawScope.drawTopView() {
    val w = size.width
    val h = size.height
    val outlineColor = Color(0xFF546E7A)
    val stroke = Stroke(width = 2.5f)

    // Main body outline (sedan top view)
    val bodyPath = Path().apply {
        // Front bumper curve
        moveTo(w * 0.25f, h * 0.08f)
        quadraticBezierTo(w * 0.50f, h * 0.02f, w * 0.75f, h * 0.08f)

        // Right side
        lineTo(w * 0.80f, h * 0.15f) // front right fender
        lineTo(w * 0.82f, h * 0.28f) // A-pillar area
        lineTo(w * 0.80f, h * 0.45f) // B-pillar
        lineTo(w * 0.82f, h * 0.60f) // rear door
        lineTo(w * 0.80f, h * 0.78f) // C-pillar
        lineTo(w * 0.75f, h * 0.88f) // rear fender

        // Rear bumper curve
        quadraticBezierTo(w * 0.50f, h * 0.98f, w * 0.25f, h * 0.88f)

        // Left side
        lineTo(w * 0.20f, h * 0.78f) // rear left fender
        lineTo(w * 0.18f, h * 0.60f) // C-pillar
        lineTo(w * 0.20f, h * 0.45f) // B-pillar
        lineTo(w * 0.18f, h * 0.28f) // A-pillar
        lineTo(w * 0.20f, h * 0.15f) // front left fender

        close()
    }
    drawPath(bodyPath, outlineColor, style = stroke)

    // Windshield
    val windshieldPath = Path().apply {
        moveTo(w * 0.28f, h * 0.22f)
        lineTo(w * 0.72f, h * 0.22f)
        lineTo(w * 0.68f, h * 0.30f)
        lineTo(w * 0.32f, h * 0.30f)
        close()
    }
    drawPath(windshieldPath, Color(0xFFB0BEC5), style = stroke)

    // Rear windshield
    val rearWindshieldPath = Path().apply {
        moveTo(w * 0.32f, h * 0.68f)
        lineTo(w * 0.68f, h * 0.68f)
        lineTo(w * 0.72f, h * 0.76f)
        lineTo(w * 0.28f, h * 0.76f)
        close()
    }
    drawPath(rearWindshieldPath, Color(0xFFB0BEC5), style = stroke)

    // Roof outline
    drawRect(
        color = Color(0xFFB0BEC5).copy(alpha = 0.3f),
        topLeft = Offset(w * 0.30f, h * 0.30f),
        size = Size(w * 0.40f, h * 0.38f),
        style = stroke
    )

    // Door lines
    drawLine(outlineColor, Offset(w * 0.18f, h * 0.45f), Offset(w * 0.82f, h * 0.45f), strokeWidth = 1.5f) // B-pillar line

    // Side mirrors
    drawCircle(outlineColor, radius = 6f, center = Offset(w * 0.12f, h * 0.27f))
    drawCircle(outlineColor, radius = 6f, center = Offset(w * 0.88f, h * 0.27f))

    // Headlights
    drawOval(
        color = Color(0xFFFFF176),
        topLeft = Offset(w * 0.22f, h * 0.06f),
        size = Size(w * 0.10f, h * 0.04f)
    )
    drawOval(
        color = Color(0xFFFFF176),
        topLeft = Offset(w * 0.68f, h * 0.06f),
        size = Size(w * 0.10f, h * 0.04f)
    )

    // Tail lights
    drawOval(
        color = Color(0xFFEF5350),
        topLeft = Offset(w * 0.22f, h * 0.88f),
        size = Size(w * 0.08f, h * 0.03f)
    )
    drawOval(
        color = Color(0xFFEF5350),
        topLeft = Offset(w * 0.70f, h * 0.88f),
        size = Size(w * 0.08f, h * 0.03f)
    )
}

private fun DrawScope.drawSideView(isLeft: Boolean) {
    val w = size.width
    val h = size.height
    val outlineColor = Color(0xFF546E7A)
    val stroke = Stroke(width = 2.5f)

    // Side profile (sedan)
    val bodyPath = Path().apply {
        // Bottom line
        moveTo(w * 0.08f, h * 0.72f)
        lineTo(w * 0.92f, h * 0.72f)

        // Rear
        lineTo(w * 0.92f, h * 0.45f)
        lineTo(w * 0.85f, h * 0.30f) // C-pillar

        // Roof
        lineTo(w * 0.70f, h * 0.20f) // rear roof edge
        lineTo(w * 0.30f, h * 0.20f) // front roof edge

        // Front
        lineTo(w * 0.18f, h * 0.30f) // A-pillar / windshield
        lineTo(w * 0.12f, h * 0.42f) // hood slope
        lineTo(w * 0.08f, h * 0.50f) // front bumper top
        lineTo(w * 0.08f, h * 0.72f) // bumper to wheel

        close()
    }
    drawPath(bodyPath, outlineColor, style = stroke)

    // Windows
    val frontWindowPath = Path().apply {
        moveTo(w * 0.30f, h * 0.22f)
        lineTo(w * 0.45f, h * 0.22f)
        lineTo(w * 0.45f, h * 0.45f)
        lineTo(w * 0.20f, h * 0.45f)
        lineTo(w * 0.30f, h * 0.22f)
    }
    drawPath(frontWindowPath, Color(0xFFB0BEC5), style = stroke)

    val rearWindowPath = Path().apply {
        moveTo(w * 0.48f, h * 0.22f)
        lineTo(w * 0.68f, h * 0.22f)
        lineTo(w * 0.78f, h * 0.35f)
        lineTo(w * 0.78f, h * 0.45f)
        lineTo(w * 0.48f, h * 0.45f)
        close()
    }
    drawPath(rearWindowPath, Color(0xFFB0BEC5), style = stroke)

    // Door line (B-pillar)
    drawLine(outlineColor, Offset(w * 0.46f, h * 0.22f), Offset(w * 0.46f, h * 0.72f), strokeWidth = 1.5f)

    // Door handles
    drawLine(outlineColor, Offset(w * 0.35f, h * 0.48f), Offset(w * 0.42f, h * 0.48f), strokeWidth = 2f)
    drawLine(outlineColor, Offset(w * 0.58f, h * 0.48f), Offset(w * 0.65f, h * 0.48f), strokeWidth = 2f)

    // Wheels
    val frontWheelX = w * 0.20f
    val rearWheelX = w * 0.75f
    val wheelY = h * 0.72f
    val wheelRadius = w * 0.08f

    // Front wheel
    drawCircle(outlineColor, radius = wheelRadius, center = Offset(frontWheelX, wheelY), style = stroke)
    drawCircle(Color(0xFF78909C), radius = wheelRadius * 0.6f, center = Offset(frontWheelX, wheelY), style = stroke)
    drawCircle(outlineColor, radius = wheelRadius * 0.15f, center = Offset(frontWheelX, wheelY))

    // Rear wheel
    drawCircle(outlineColor, radius = wheelRadius, center = Offset(rearWheelX, wheelY), style = stroke)
    drawCircle(Color(0xFF78909C), radius = wheelRadius * 0.6f, center = Offset(rearWheelX, wheelY), style = stroke)
    drawCircle(outlineColor, radius = wheelRadius * 0.15f, center = Offset(rearWheelX, wheelY))

    // Headlight / tail light
    if (isLeft) {
        // Headlight on left (front is right of screen → no, side view: front is left)
        drawOval(
            color = Color(0xFFFFF176),
            topLeft = Offset(w * 0.08f, h * 0.42f),
            size = Size(w * 0.04f, h * 0.08f)
        )
        // Tail light
        drawOval(
            color = Color(0xFFEF5350),
            topLeft = Offset(w * 0.90f, h * 0.42f),
            size = Size(w * 0.03f, h * 0.08f)
        )
    } else {
        // Right side: front is right
        drawOval(
            color = Color(0xFFFFF176),
            topLeft = Offset(w * 0.88f, h * 0.42f),
            size = Size(w * 0.04f, h * 0.08f)
        )
        drawOval(
            color = Color(0xFFEF5350),
            topLeft = Offset(w * 0.07f, h * 0.42f),
            size = Size(w * 0.03f, h * 0.08f)
        )
    }
}

// =============================================================================
// Damage Mark Drawing
// =============================================================================

private fun DrawScope.drawDamageMark(mark: BodyMark) {
    val x = (mark.x ?: return) * size.width
    val y = (mark.y ?: return) * size.height

    val color = when (mark.severity?.lowercase()) {
        "severe" -> Color(0xFFE53935)
        "moderate" -> Color(0xFFFF9800)
        "minor" -> Color(0xFFFFEB3B)
        else -> Color(0xFFFF9800)
    }

    // Outer circle
    drawCircle(
        color = color.copy(alpha = 0.3f),
        radius = 20f,
        center = Offset(x, y)
    )
    // Inner filled circle
    drawCircle(
        color = color,
        radius = 10f,
        center = Offset(x, y)
    )
    // Border
    drawCircle(
        color = Color.White,
        radius = 10f,
        center = Offset(x, y),
        style = Stroke(width = 2f)
    )

    // AI sparkle indicator
    if (mark.aiDetected) {
        drawCircle(
            color = Color(0xFF2196F3),
            radius = 5f,
            center = Offset(x + 12f, y - 12f)
        )
    }
}

