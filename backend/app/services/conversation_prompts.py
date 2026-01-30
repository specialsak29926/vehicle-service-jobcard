"""
Conversation Prompts - Simple English prompts for AI intake assistant.

These prompts are used by the TTS service to speak to customers
in clear, simple English.
"""

from typing import Optional


# Conversation flow prompts (Simple English)
PROMPTS = {
    # Welcome and phone number
    "welcome": (
        "Hello! Welcome to the service center. "
        "May I have your phone number please?"
    ),

    # New customer flow
    "ask_name": (
        "Thank you! What is your name?"
    ),
    "ask_vehicle_registration": (
        "Please tell me your vehicle registration number."
    ),
    "ask_vehicle_model": (
        "What is the model of your Maruti Suzuki vehicle? "
        "For example, Swift, Baleno, Alto, WagonR, or Brezza."
    ),
    "ask_vehicle_year": (
        "When did you purchase your vehicle? "
        "Please tell me the year."
    ),
    "ask_vehicle_mileage": (
        "What is the current mileage on your odometer in kilometers?"
    ),

    # Returning customer flow
    "returning_customer_confirm": (
        "Welcome back, {customer_name}! "
        "Is this visit for your {vehicle_make} {vehicle_model} with registration {registration}?"
    ),
    "returning_customer_confirm_yes": (
        "Great!"
    ),
    "returning_customer_different_vehicle": (
        "No problem. Which vehicle are you here for today?"
    ),

    # Feedback (optional for returning customers)
    "ask_feedback": (
        "Your last service was on {service_date}. "
        "How was your experience? "
        "You can share your feedback or say 'skip' to continue."
    ),
    "feedback_thanks": (
        "Thank you for your feedback!"
    ),

    # Problem description
    "ask_problem": (
        "What problem are you facing with your vehicle today? "
        "Please describe it in detail."
    ),
    "ask_followup": (
        "Is there anything else you would like to add? "
        "If not, you can say 'done' or 'that's all'."
    ),

    # Vehicle photos
    "ask_photos": (
        "Now, could you please take some photos of your vehicle? "
        "Take photos from different sides — front, back, left, and right. "
        "Also take a photo of your fuel meter and odometer reading. "
        "This will help us assess the condition better. "
        "Tap the camera button to start, then submit when done."
    ),

    # Confirmation
    "confirm_summary": (
        "Let me confirm. {summary} "
        "Is this correct? Please say yes or no."
    ),
    "confirm_correction": (
        "What would you like to correct?"
    ),

    # Completion
    "thank_you": (
        "Thank you! Your service request has been submitted. "
        "Our AI is now analyzing your information. Please wait a moment."
    ),
    "job_card_ready": (
        "Your job card is ready. Your job card number is: {job_card_number}. "
        "The dealer will review it and contact you shortly."
    ),

    # Error handling
    "did_not_understand": (
        "Sorry, I didn't understand that. "
        "Could you please repeat?"
    ),
    "invalid_phone": (
        "That doesn't seem like a valid phone number. "
        "Please provide a 10 digit phone number."
    ),
    "timeout_warning": (
        "Are you still there? "
        "Please respond or I'll have to end the session."
    ),
    "session_ended": (
        "The session has ended. "
        "Please start again if you need assistance."
    ),

    # Skip responses
    "skip_acknowledged": (
        "Okay, let's continue."
    ),
}


def get_prompt(key: str, **kwargs) -> str:
    """
    Get a prompt by key with optional variable substitution.

    Args:
        key: Prompt key from PROMPTS dict
        **kwargs: Variables to substitute in the prompt

    Returns:
        Formatted prompt string

    Example:
        get_prompt("returning_customer_confirm",
                   customer_name="Raj",
                   vehicle_make="Maruti",
                   vehicle_model="Swift",
                   registration="MH12AB1234")
    """
    prompt = PROMPTS.get(key, "")
    if kwargs:
        try:
            prompt = prompt.format(**kwargs)
        except KeyError as e:
            # Return prompt without substitution if variable missing
            pass
    return prompt


def get_summary_text(
    customer_name: str,
    vehicle_info: str,
    problem_description: str,
    is_returning: bool = False,
    feedback: Optional[str] = None,
) -> str:
    """
    Generate a summary text for confirmation.

    Args:
        customer_name: Customer's name
        vehicle_info: Vehicle make/model/registration
        problem_description: The problem described by customer
        is_returning: Whether this is a returning customer
        feedback: Optional feedback from returning customer

    Returns:
        Summary text for TTS
    """
    parts = [
        f"Customer: {customer_name}",
        f"Vehicle: {vehicle_info}",
    ]

    if is_returning:
        parts.append("Returning customer")

    if feedback:
        parts.append(f"Previous service feedback: {feedback}")

    parts.append(f"Current problem: {problem_description}")

    return ". ".join(parts)


# LLM prompt template for job card generation with full context
INTAKE_LLM_PROMPT = """
You are analyzing a vehicle service request with full customer context.
Generate a detailed job card based on the following information.

## Customer Information
- Name: {customer_name}
- Phone: {customer_phone}
- Customer Type: {customer_type}
- Previous Visits: {visit_count}

## Vehicle Information
- Registration: {registration}
- Make: {vehicle_make}
- Model: {vehicle_model}
- Year: {vehicle_year}
- Current Mileage: {mileage} km

## Service History
{service_history}

## Previous Service Feedback
{feedback}

## Current Problem Description
{problem_description}

## Additional Details from Customer
{followup_details}

Based on this complete context, analyze the problem and generate a detailed job card with:

1. **Identified Issues**: List all potential issues based on the problem description
2. **Recommended Services**: Services needed to address each issue
3. **Parts Likely Needed**: Estimate parts that may need replacement
4. **Priority Level**: HIGH, MEDIUM, or LOW based on safety and urgency
5. **Estimated Time**: Approximate service duration
6. **Cost Estimate**: Rough estimate in INR

Consider the service history when making recommendations. If this is a recurring issue, note that.
If the customer provided negative feedback about previous service, address those concerns.

Respond in JSON format with the following structure:
{{
    "identified_issues": [
        {{"issue": "description", "severity": "HIGH/MEDIUM/LOW", "related_to_history": true/false}}
    ],
    "recommended_services": [
        {{"service": "name", "description": "details", "priority": "HIGH/MEDIUM/LOW"}}
    ],
    "parts_needed": [
        {{"part": "name", "quantity": 1, "estimated_cost": 0}}
    ],
    "overall_priority": "HIGH/MEDIUM/LOW",
    "estimated_hours": 0.0,
    "estimated_cost_inr": 0,
    "notes_for_technician": "any special notes",
    "customer_communication": "message for customer"
}}
"""


def get_llm_prompt(
    customer_name: str,
    customer_phone: str,
    customer_type: str,
    visit_count: int,
    registration: str,
    vehicle_make: str,
    vehicle_model: str,
    vehicle_year: Optional[int],
    mileage: Optional[int],
    service_history: str,
    feedback: str,
    problem_description: str,
    followup_details: str,
) -> str:
    """
    Generate the LLM prompt for job card creation.

    Args:
        All customer and vehicle details collected during conversation

    Returns:
        Formatted LLM prompt
    """
    return INTAKE_LLM_PROMPT.format(
        customer_name=customer_name,
        customer_phone=customer_phone,
        customer_type=customer_type,
        visit_count=visit_count,
        registration=registration,
        vehicle_make=vehicle_make,
        vehicle_model=vehicle_model,
        vehicle_year=vehicle_year or "Unknown",
        mileage=mileage or "Unknown",
        service_history=service_history or "No previous service history",
        feedback=feedback or "No feedback provided",
        problem_description=problem_description,
        followup_details=followup_details or "None",
    )
