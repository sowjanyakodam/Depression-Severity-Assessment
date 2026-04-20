
from django.core.files.storage import FileSystemStorage
from django.conf import settings
import os
import cv2
import numpy as np
from joblib import load
from skimage.feature import local_binary_pattern
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from .forms import RegisterForm 
from .models import Prediction
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
import logging
from django.http import JsonResponse
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib.auth.views import LogoutView
from django.contrib.auth import logout
from django.core.files.base import ContentFile
from .forms import FeedbackForm
from .models import Feedback, TestHistory




class CustomLogoutView(LogoutView):
    def get(self, request, *args, **kwargs):
        return self.post(request, *args, **kwargs)


logger = logging.getLogger(__name__)
# Create your views here.
def home_view(request):
    return render(request, 'depression_app/home.html')
# Load your models (make sure .pkl files are in the right path)
binary_model = load(os.path.join(settings.BASE_DIR, 'models/binary_depression_model.pkl'))
severity_model = load(os.path.join(settings.BASE_DIR, 'models/severity_classification_model.pkl'))

IMG_SIZE = 48

def preprocess_image(image_path):
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image: {image_path}")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (IMG_SIZE, IMG_SIZE))
    equalized = cv2.equalizeHist(resized)
    _, otsu = cv2.threshold(equalized, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return otsu


def extract_lbp_features(image):
    lbp = local_binary_pattern(image, P=8, R=1, method='uniform')
    hist, _ = np.histogram(lbp.ravel(), bins=np.arange(0, 11), range=(0, 10))
    hist = hist.astype('float')
    hist /= (hist.sum() + 1e-6)
    return hist

logger = logging.getLogger(__name__)


@login_required(login_url='login')
def predict_view(request):
    if request.method == 'POST' and request.FILES.get('image'):
        uploaded_file = request.FILES['image']
        original_name = getattr(uploaded_file, 'name', 'uploaded.png')  # safe access

        try:
            # Use original name or fallback to 'uploaded.png'
            original_name = uploaded_file.name or 'uploaded.png'
            fs = FileSystemStorage()
            filename = fs.save(original_name, uploaded_file)
            file_path = fs.path(filename)

            logger.info(f"File saved at: {file_path}")  # Log the file path

            img = preprocess_image(file_path)
            features = extract_lbp_features(img).reshape(1, -1)

            binary_pred = binary_model.predict(features)[0]
            severity_result = "Not Depressed"

            if binary_pred == 1:
                severity_pred = severity_model.predict(features)[0]
                severity_map = {1: "Mild", 2: "Moderate", 3: "Severe"}
                severity_result = f"{severity_map.get(severity_pred, 'Unknown')} Depression"

            # Save to DB if logged in
            if request.user.is_authenticated:
                Prediction.objects.create(
                    user=request.user,
                    image=uploaded_file,
                    binary_result='Depressed' if binary_pred else 'Not Depressed',
                    severity_result=severity_result if binary_pred else 'No Depression'
                )

            TestHistory.objects.create(
                user=request.user,
                image=uploaded_file,
                severity=severity_result,
            )

            return JsonResponse({
                'success': True,
                'binary_result': 'Depressed' if binary_pred else 'Not Depressed',
                'severity_result': severity_result,
                'message': 'Prediction completed successfully'
            })

        except Exception as e:
            logger.error(f"Error processing image: {e}")
            return JsonResponse({'success': False, 'error': str(e)})

    return JsonResponse({'success': False, 'error': 'Invalid request'})

logger = logging.getLogger(__name__)
def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            # After login, show a welcome message
            messages.success(request, f"Welcome {user.username}!")
            return redirect('home')
        else:
            # Pass error in a way template understands
            return render(request, 'depression_app/login.html', {'error_message': 'Invalid credentials. Please try again.'})

    return render(request, 'depression_app/login.html')

from django.contrib.auth import logout

def logout_view(request):
    logout(request)
    return redirect('login')  # or 'home'


from django.contrib.auth import login, get_backends
def register_view(request):
    if request.user.is_authenticated:
        return redirect('profile')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']

            if User.objects.filter(username=username).exists():
                form.add_error('username', 'A user with that username already exists.')
            else:
                user = User.objects.create_user(username=username, email=email, password=password)
                login(request, user)  # Automatically logs the user in
                messages.success(request, "Account created and logged in successfully!")
                return redirect('test')  # Redirect to test page after signup

    else:
        form = RegisterForm()

    return render(request, 'depression_app/register.html', {'form': form})
    
def profile_view(request):
    user_predictions = Prediction.objects.filter(user=request.user).order_by('-uploaded_at')
    return render(request, 'depression_app/profile.html', {'predictions': user_predictions})

@login_required(login_url='login')
def test_view(request):
    return render(request, 'depression_app/test.html')

def contact_view(request):
    return render(request, 'depression_app/contact.html')
def about_view(request):
    return render(request, 'depreesion_app/about.html')

def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password']
            )
            user.save()
            
            messages.success(request, 'Account created successfully! Please log in.')
            return redirect('login')
    else:
        print(form.errors)

        form = RegisterForm()
    return render(request, 'depression_app/register.html', {'form': form})

from django.contrib import messages

def feedback_view(request):
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thank you! Your feedback has been submitted successfully.")
            print("Form submitted. Message added.")
            return redirect('feedback')
    else:
        form = FeedbackForm()
    feedbacks = Feedback.objects.order_by('-created_at')[:5]
    return render(request, 'feedback.html', {'form': form, 'feedbacks': feedbacks})

def history_view(request):
    history = TestHistory.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'depression_app/history.html', {'history': history})           