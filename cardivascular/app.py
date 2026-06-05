from flask import Flask, render_template, request, jsonify, url_for
from PIL import Image
import torch
from torchvision import transforms, models
import os
import uuid
import time

# -------------------------
# Model Definition
# -------------------------
class MultiOutputResNet(torch.nn.Module):
    def __init__(self, num_outputs=14):
        super().__init__()
        self.backbone = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2)
        in_features = self.backbone.fc.in_features
        self.backbone.fc = torch.nn.Identity()
        self.fc = torch.nn.Sequential(
            torch.nn.Linear(in_features, 256),
            torch.nn.ReLU(),
            torch.nn.Linear(256, num_outputs)
        )
    
    def forward(self, x):
        x = self.backbone(x)
        x = self.fc(x)
        return x

# -------------------------
# Flask App
# -------------------------
app = Flask(__name__)
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

# Load model
model = MultiOutputResNet(num_outputs=14).to(DEVICE)
model.load_state_dict(torch.load("checkpoints/retina_multioutput.pth", map_location=DEVICE))
model.eval()

transform = transforms.Compose([
    transforms.Resize((224,224)),
    transforms.ToTensor(),
    transforms.Normalize([0.5, 0.5, 0.5],[0.5, 0.5, 0.5])
])

feature_names = ['age','sex','cp','trestbps','chol','fbs','restecg',
                 'thalach','exang','oldpeak','slope','ca','thal','target']

# Feature metadata with full names and descriptions
feature_metadata = {
    'age': {
        'full_name': 'Age',
        'description': 'Age of the patient in years',
        'unit': 'years'
    },
    'sex': {
        'full_name': 'Sex',
        'description': 'Gender of the patient (1 = Male, 0 = Female)',
        'unit': ''
    },
    'cp': {
        'full_name': 'Chest Pain Type',
        'description': 'Type of chest pain experienced (0 = Typical Angina, 1 = Atypical Angina, 2 = Non-anginal Pain, 3 = Asymptomatic)',
        'unit': ''
    },
    'trestbps': {
        'full_name': 'Resting Blood Pressure',
        'description': 'Resting blood pressure measured in mm Hg on admission to the hospital',
        'unit': 'mm Hg'
    },
    'chol': {
        'full_name': 'Serum Cholesterol',
        'description': 'Serum cholesterol level in mg/dl',
        'unit': 'mg/dl'
    },
    'fbs': {
        'full_name': 'Fasting Blood Sugar',
        'description': 'Fasting blood sugar > 120 mg/dl (1 = True, 0 = False)',
        'unit': ''
    },
    'restecg': {
        'full_name': 'Resting ECG Results',
        'description': 'Resting electrocardiographic results (0 = Normal, 1 = ST-T Wave Abnormality, 2 = Left Ventricular Hypertrophy)',
        'unit': ''
    },
    'thalach': {
        'full_name': 'Maximum Heart Rate',
        'description': 'Maximum heart rate achieved during exercise',
        'unit': 'bpm'
    },
    'exang': {
        'full_name': 'Exercise Induced Angina',
        'description': 'Exercise induced angina (1 = Yes, 0 = No)',
        'unit': ''
    },
    'oldpeak': {
        'full_name': 'ST Depression',
        'description': 'ST depression induced by exercise relative to rest',
        'unit': ''
    },
    'slope': {
        'full_name': 'ST Segment Slope',
        'description': 'Slope of the peak exercise ST segment (0 = Upsloping, 1 = Flat, 2 = Downsloping)',
        'unit': ''
    },
    'ca': {
        'full_name': 'Number of Major Vessels',
        'description': 'Number of major vessels (0-4) colored by fluoroscopy',
        'unit': ''
    },
    'thal': {
        'full_name': 'Thalassemia',
        'description': 'Thalassemia type (0 = Normal, 1 = Fixed Defect, 2 = Reversible Defect)',
        'unit': ''
    },
    'target': {
        'full_name': 'Heart Disease Presence',
        'description': 'Diagnosis of heart disease (1 = Disease Present, 0 = No Disease)',
        'unit': ''
    }
}

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

PREDICTIONS = {}

def compute_level(r):
    if r < 0.2:
        return 1
    elif r < 0.4:
        return 2
    elif r < 0.6:
        return 3
    elif r < 0.8:
        return 4
    else:
        return 5

# -------------------------
# Routes
# -------------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    if 'file' not in request.files:
        return jsonify({'error':'No file uploaded'})
    
    file = request.files['file']
    filename = str(uuid.uuid4()) + ".jpg"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)
    
    img = Image.open(filepath).convert("RGB")
    img_tensor = transform(img).unsqueeze(0).to(DEVICE)
    
    time.sleep(2)
    with torch.no_grad():
        output = model(img_tensor)
    output = output.cpu().numpy()[0]
    
    # Risk
    risk_value = float(output[-1])
    level = compute_level(risk_value)
    risk_label = f"Level {level}"
    
    # Prepare feature dictionary with proper constraints
    features_dict = {}
    for name, val in zip(feature_names, output):
        if name == 'sex':
            # Gender: constrain to 0 or 1
            features_dict[name] = int(round(max(0, min(1, val))))
        elif name in ['fbs', 'exang', 'target']:
            # Binary features: constrain to 0 or 1
            features_dict[name] = int(round(max(0, min(1, val))))
        elif name in ['cp', 'restecg', 'slope', 'thal']:
            # Categorical features: round to nearest integer
            features_dict[name] = int(round(val))
        elif name == 'ca':
            # ca: 0-4 range
            features_dict[name] = int(round(max(0, min(4, val))))
        else:
            # Continuous features (age, trestbps, chol, thalach, oldpeak)
            features_dict[name] = float(val)
    
    # Get recommendations based on risk level
    recommendations = get_recommendations(level)
    
    pid = filename
    display_pct = max(0.0, min(100.0, risk_value * 100.0))
    PREDICTIONS[pid] = {
        'risk_value': risk_value,
        'risk_label': risk_label,
        'level': level,
        'display_pct': display_pct,
        'features': features_dict,
        'feature_metadata': feature_metadata,
        'recommendations': recommendations,
        'image_url': url_for('static', filename=f"uploads/{filename}")
    }
    return jsonify({ 'id': pid, **PREDICTIONS[pid] })

def get_recommendations(level):
    """Generate personalized recommendations based on risk level"""
    
    # Food recommendations
    if level <= 2:
        food_recommended = [
            'Leafy greens (spinach, kale, collard greens)',
            'Whole grains (oats, quinoa, brown rice)',
            'Fatty fish (salmon, mackerel, sardines)',
            'Berries (blueberries, strawberries)',
            'Nuts and seeds (almonds, walnuts, chia seeds)',
            'Legumes (beans, lentils, chickpeas)',
            'Avocados and olive oil',
            'Low-fat dairy products'
        ]
        food_avoid = [
            'Excessive salt and sodium',
            'Processed meats',
            'Sugary beverages',
            'Trans fats and fried foods'
        ]
    elif level == 3:
        food_recommended = [
            'Leafy greens and cruciferous vegetables',
            'Whole grains (steel-cut oats, quinoa)',
            'Fatty fish (3-4 times per week)',
            'Berries and citrus fruits',
            'Nuts (unsalted, 1 handful daily)',
            'Legumes and beans',
            'Extra virgin olive oil',
            'Fat-free or low-fat dairy'
        ]
        food_avoid = [
            'High-sodium foods (>1500mg/day)',
            'Red and processed meats',
            'Sugary foods and drinks',
            'Saturated and trans fats',
            'Alcohol (limit intake)'
        ]
    else:  # level 4-5
        food_recommended = [
            'Dark leafy greens (daily)',
            'Whole grains (100% whole wheat)',
            'Fatty fish (salmon, 4+ times/week)',
            'Berries (daily serving)',
            'Nuts (unsalted, measured portions)',
            'Legumes (daily)',
            'Olive oil (primary fat source)',
            'Fat-free dairy only'
        ]
        food_avoid = [
            'All processed foods',
            'Red meat and processed meats',
            'Added sugars and sweeteners',
            'Saturated fats',
            'High-sodium foods (strict <1500mg/day)',
            'Alcohol',
            'Fried foods'
        ]
    
    # Lifestyle recommendations
    lifestyle = [
        {
            'id': 'exercise',
            'icon': '🏃',
            'title': 'Regular Exercise',
            'summary': 'At least 150 minutes of moderate aerobic activity or 75 minutes of vigorous activity per week.',
            'category': 'Physical Activity'
        },
        {
            'id': 'diet',
            'icon': '🥗',
            'title': 'Heart-Healthy Diet',
            'summary': 'Follow a balanced diet rich in fruits, vegetables, whole grains, and lean proteins.',
            'category': 'Nutrition'
        },
        {
            'id': 'stress',
            'icon': '🧘',
            'title': 'Stress Management',
            'summary': 'Practice relaxation techniques like meditation, yoga, or deep breathing exercises.',
            'category': 'Mental Health'
        },
        {
            'id': 'checkups',
            'icon': '🏥',
            'title': 'Regular Check-ups',
            'summary': 'Schedule annual health screenings to monitor your cardiovascular health.',
            'category': 'Prevention'
        },
        {
            'id': 'sleep',
            'icon': '😴',
            'title': 'Quality Sleep',
            'summary': 'Aim for 7-9 hours of quality sleep each night for optimal heart health.',
            'category': 'Lifestyle'
        },
        {
            'id': 'smoking',
            'icon': '🚭',
            'title': 'Quit Smoking',
            'summary': 'If you smoke, quitting is the single best thing you can do for your heart.',
            'category': 'Prevention'
        }
    ]
    
    return {
        'food': {
            'recommended': food_recommended,
            'avoid': food_avoid
        },
        'lifestyle': lifestyle
    }

@app.route('/results/<pid>')
def results(pid):
    data = PREDICTIONS.get(pid)
    if not data:
        return render_template('result.html', error=True)
    return render_template('result.html', data=data)

@app.route('/recommendation/<category>/<int:level>')
def recommendation_detail(category, level):
    """Display detailed information for a specific recommendation"""
    level = max(1, min(5, level))
    
    details = {
        'exercise': {
            'title': 'Regular Exercise Program',
            'icon': '🏃',
            'content': '''
                <h3>Complete Exercise Implementation Plan</h3>
                
                <h4>Getting Started (Weeks 1-2)</h4>
                <ul>
                    <li><strong>Duration:</strong> Start with 15-20 minutes daily</li>
                    <li><strong>Frequency:</strong> 5 days per week</li>
                    <li><strong>Intensity:</strong> Light to moderate (you can talk while exercising)</li>
                    <li><strong>Activities:</strong> Walking, light cycling, swimming</li>
                </ul>
                
                <h4>Building Endurance (Weeks 3-4)</h4>
                <ul>
                    <li><strong>Duration:</strong> Increase to 25-30 minutes</li>
                    <li><strong>Frequency:</strong> 5-6 days per week</li>
                    <li><strong>Intensity:</strong> Moderate (slightly breathless but can still talk)</li>
                    <li><strong>Activities:</strong> Brisk walking, cycling, swimming, dancing</li>
                </ul>
                
                <h4>Maintenance Phase (Week 5+)</h4>
                <ul>
                    <li><strong>Duration:</strong> 30-45 minutes per session</li>
                    <li><strong>Frequency:</strong> 5-7 days per week</li>
                    <li><strong>Intensity:</strong> Mix of moderate and vigorous</li>
                    <li><strong>Activities:</strong> Jogging, cycling, swimming, aerobics, sports</li>
                </ul>
                
                <h4>Recommended Exercises</h4>
                <ul>
                    <li><strong>Aerobic:</strong> Walking, jogging, cycling, swimming, dancing</li>
                    <li><strong>Strength Training:</strong> 2-3 times per week (all major muscle groups)</li>
                    <li><strong>Flexibility:</strong> Daily stretching or yoga</li>
                    <li><strong>Balance:</strong> Tai chi or balance exercises (especially for older adults)</li>
                </ul>
                
                <h4>Safety Guidelines</h4>
                <ul>
                    <li>Always warm up for 5-10 minutes before exercise</li>
                    <li>Cool down for 5-10 minutes after exercise</li>
                    <li>Stay hydrated - drink water before, during, and after</li>
                    <li>Stop if you experience chest pain, severe shortness of breath, or dizziness</li>
                    <li>Consult your doctor before starting if you have existing heart conditions</li>
                </ul>
                
                <h4>Monitoring Your Progress</h4>
                <ul>
                    <li>Track your heart rate during exercise</li>
                    <li>Target heart rate: 50-85% of maximum (220 - your age)</li>
                    <li>Keep an exercise log or use a fitness tracker</li>
                    <li>Gradually increase intensity and duration</li>
                </ul>
            '''
        },
        'diet': {
            'title': 'Heart-Healthy Diet Guidelines',
            'icon': '🥗',
            'content': '''
                <h3>Comprehensive Dietary Guidelines</h3>
                
                <h4>Daily Meal Structure</h4>
                <ul>
                    <li><strong>Breakfast:</strong> Whole grain cereal with berries and low-fat milk, or oatmeal with nuts</li>
                    <li><strong>Mid-Morning Snack:</strong> Fresh fruit or handful of unsalted nuts</li>
                    <li><strong>Lunch:</strong> Grilled fish or chicken with large salad and whole grain bread</li>
                    <li><strong>Afternoon Snack:</strong> Vegetable sticks with hummus or low-fat yogurt</li>
                    <li><strong>Dinner:</strong> Lean protein, steamed vegetables, and quinoa or brown rice</li>
                </ul>
                
                <h4>Portion Control</h4>
                <ul>
                    <li><strong>Vegetables:</strong> Fill half your plate</li>
                    <li><strong>Protein:</strong> Palm-sized portion (3-4 oz)</li>
                    <li><strong>Whole Grains:</strong> Fist-sized portion (1 cup cooked)</li>
                    <li><strong>Healthy Fats:</strong> Thumb-sized portion (1-2 tablespoons)</li>
                </ul>
                
                <h4>Key Nutrients for Heart Health</h4>
                <ul>
                    <li><strong>Omega-3 Fatty Acids:</strong> Fatty fish, walnuts, flaxseeds</li>
                    <li><strong>Fiber:</strong> 25-30g daily from whole grains, fruits, vegetables</li>
                    <li><strong>Potassium:</strong> Bananas, sweet potatoes, spinach</li>
                    <li><strong>Magnesium:</strong> Nuts, seeds, leafy greens</li>
                    <li><strong>Antioxidants:</strong> Berries, dark chocolate (70%+ cocoa)</li>
                </ul>
                
                <h4>Sodium Reduction Strategies</h4>
                <ul>
                    <li>Limit to less than 2,300mg per day (1,500mg if high risk)</li>
                    <li>Read nutrition labels carefully</li>
                    <li>Cook at home more often</li>
                    <li>Use herbs and spices instead of salt</li>
                    <li>Avoid processed and packaged foods</li>
                </ul>
                
                <h4>Meal Preparation Tips</h4>
                <ul>
                    <li>Grill, bake, or steam instead of frying</li>
                    <li>Use olive oil or avocado oil for cooking</li>
                    <li>Prepare meals in advance for the week</li>
                    <li>Keep healthy snacks readily available</li>
                    <li>Drink plenty of water throughout the day</li>
                </ul>
            '''
        },
        'stress': {
            'title': 'Stress Management Techniques',
            'icon': '🧘',
            'content': '''
                <h3>Comprehensive Stress Management Program</h3>
                
                <h4>Daily Relaxation Techniques</h4>
                <ul>
                    <li><strong>Deep Breathing:</strong> 4-7-8 technique (inhale 4 counts, hold 7, exhale 8)</li>
                    <li><strong>Progressive Muscle Relaxation:</strong> Tense and release each muscle group</li>
                    <li><strong>Mindfulness Meditation:</strong> 10-20 minutes daily</li>
                    <li><strong>Guided Imagery:</strong> Visualize peaceful, calming scenes</li>
                </ul>
                
                <h4>Meditation Practice</h4>
                <ul>
                    <li><strong>Morning Meditation:</strong> 10 minutes upon waking</li>
                    <li><strong>Mindful Breathing:</strong> Focus on breath throughout the day</li>
                    <li><strong>Evening Reflection:</strong> 10 minutes before bed</li>
                    <li><strong>Apps to Try:</strong> Headspace, Calm, Insight Timer</li>
                </ul>
                
                <h4>Yoga for Heart Health</h4>
                <ul>
                    <li><strong>Gentle Poses:</strong> Child's pose, cat-cow, seated forward bend</li>
                    <li><strong>Breathing Exercises:</strong> Pranayama techniques</li>
                    <li><strong>Frequency:</strong> 3-4 times per week, 20-30 minutes</li>
                    <li><strong>Benefits:</strong> Reduces blood pressure, improves flexibility, calms mind</li>
                </ul>
                
                <h4>Lifestyle Stress Reducers</h4>
                <ul>
                    <li><strong>Time Management:</strong> Prioritize tasks, delegate when possible</li>
                    <li><strong>Social Connections:</strong> Spend time with friends and family</li>
                    <li><strong>Hobbies:</strong> Engage in activities you enjoy</li>
                    <li><strong>Nature:</strong> Spend time outdoors, practice forest bathing</li>
                    <li><strong>Laughter:</strong> Watch comedy, spend time with positive people</li>
                </ul>
                
                <h4>When to Seek Professional Help</h4>
                <ul>
                    <li>Persistent anxiety or depression</li>
                    <li>Difficulty sleeping for extended periods</li>
                    <li>Physical symptoms (headaches, chest pain)</li>
                    <li>Inability to cope with daily activities</li>
                    <li>Consider therapy or counseling</li>
                </ul>
            '''
        },
        'checkups': {
            'title': 'Regular Health Screening Schedule',
            'icon': '🏥',
            'content': '''
                <h3>Comprehensive Health Monitoring Plan</h3>
                
                <h4>Annual Screenings</h4>
                <ul>
                    <li><strong>Blood Pressure:</strong> Check at every doctor visit (at least yearly)</li>
                    <li><strong>Cholesterol Panel:</strong> Every 4-6 years (more often if high risk)</li>
                    <li><strong>Blood Glucose:</strong> Every 3 years starting at age 45</li>
                    <li><strong>Body Mass Index (BMI):</strong> At every visit</li>
                    <li><strong>Electrocardiogram (ECG):</strong> Baseline at age 40, then as recommended</li>
                </ul>
                
                <h4>At-Home Monitoring</h4>
                <ul>
                    <li><strong>Blood Pressure:</strong> Daily if high risk, weekly otherwise</li>
                    <li><strong>Weight:</strong> Weekly at the same time</li>
                    <li><strong>Heart Rate:</strong> Check resting heart rate weekly</li>
                    <li><strong>Symptoms Log:</strong> Track any chest pain, shortness of breath, fatigue</li>
                </ul>
                
                <h4>Specialist Consultations</h4>
                <ul>
                    <li><strong>Cardiologist:</strong> Annually if high risk, or as recommended</li>
                    <li><strong>Nutritionist:</strong> Initial consultation, then follow-ups as needed</li>
                    <li><strong>Exercise Physiologist:</strong> For personalized exercise plan</li>
                </ul>
                
                <h4>Important Tests to Discuss</h4>
                <ul>
                    <li><strong>Stress Test:</strong> If experiencing symptoms or high risk</li>
                    <li><strong>Echocardiogram:</strong> To assess heart structure and function</li>
                    <li><strong>Coronary Calcium Scan:</strong> For risk assessment in certain cases</li>
                    <li><strong>Carotid Ultrasound:</strong> To check for arterial blockages</li>
                </ul>
                
                <h4>Preparing for Your Appointment</h4>
                <ul>
                    <li>List all medications and supplements</li>
                    <li>Note any symptoms or concerns</li>
                    <li>Bring family health history</li>
                    <li>Prepare questions for your doctor</li>
                    <li>Bring previous test results</li>
                </ul>
            '''
        },
        'sleep': {
            'title': 'Quality Sleep for Heart Health',
            'icon': '😴',
            'content': '''
                <h3>Comprehensive Sleep Improvement Plan</h3>
                
                <h4>Optimal Sleep Duration</h4>
                <ul>
                    <li><strong>Adults (18-64):</strong> 7-9 hours per night</li>
                    <li><strong>Older Adults (65+):</strong> 7-8 hours per night</li>
                    <li><strong>Consistency:</strong> Go to bed and wake up at the same time daily</li>
                </ul>
                
                <h4>Sleep Hygiene Practices</h4>
                <ul>
                    <li><strong>Bedroom Environment:</strong> Cool (60-67°F), dark, and quiet</li>
                    <li><strong>Comfortable Bedding:</strong> Supportive mattress and pillows</li>
                    <li><strong>No Electronics:</strong> Remove TV, phone, computer from bedroom</li>
                    <li><strong>Blackout Curtains:</strong> Block external light sources</li>
                </ul>
                
                <h4>Pre-Sleep Routine (1-2 hours before bed)</h4>
                <ul>
                    <li><strong>Dim Lights:</strong> Reduce blue light exposure</li>
                    <li><strong>Relaxation:</strong> Read, gentle stretching, warm bath</li>
                    <li><strong>Avoid Stimulants:</strong> No caffeine after 2 PM</li>
                    <li><strong>Light Snack:</strong> If hungry, eat something light (avoid heavy meals)</li>
                    <li><strong>Meditation:</strong> 10 minutes of calming meditation</li>
                </ul>
                
                <h4>Foods That Promote Sleep</h4>
                <ul>
                    <li><strong>Tryptophan-Rich:</strong> Turkey, chicken, eggs, cheese</li>
                    <li><strong>Magnesium:</strong> Almonds, spinach, bananas</li>
                    <li><strong>Melatonin:</strong> Tart cherries, walnuts</li>
                    <li><strong>Herbal Tea:</strong> Chamomile, valerian root</li>
                </ul>
                
                <h4>Dealing with Sleep Problems</h4>
                <ul>
                    <li><strong>Can't Fall Asleep:</strong> Get up after 20 minutes, do quiet activity</li>
                    <li><strong>Night Waking:</strong> Practice relaxation techniques, avoid checking time</li>
                    <li><strong>Sleep Apnea:</strong> Consult doctor if you snore loudly or gasp during sleep</li>
                    <li><strong>Insomnia:</strong> Consider cognitive behavioral therapy for insomnia (CBT-I)</li>
                </ul>
                
                <h4>Sleep and Heart Health Connection</h4>
                <ul>
                    <li>Poor sleep increases risk of high blood pressure</li>
                    <li>Sleep deprivation raises stress hormones</li>
                    <li>Quality sleep helps regulate metabolism</li>
                    <li>Adequate rest supports immune function</li>
                </ul>
            '''
        },
        'smoking': {
            'title': 'Quit Smoking Program',
            'icon': '🚭',
            'content': '''
                <h3>Complete Smoking Cessation Plan</h3>
                
                <h4>Benefits of Quitting</h4>
                <ul>
                    <li><strong>20 Minutes:</strong> Heart rate and blood pressure drop</li>
                    <li><strong>12 Hours:</strong> Carbon monoxide level in blood returns to normal</li>
                    <li><strong>2-12 Weeks:</strong> Circulation improves, lung function increases</li>
                    <li><strong>1 Year:</strong> Heart disease risk is half that of a smoker</li>
                    <li><strong>5 Years:</strong> Stroke risk reduced to that of a non-smoker</li>
                </ul>
                
                <h4>Preparation Phase</h4>
                <ul>
                    <li><strong>Set a Quit Date:</strong> Choose a specific date within the next 2 weeks</li>
                    <li><strong>Identify Triggers:</strong> Note when and why you smoke</li>
                    <li><strong>Tell Others:</strong> Inform friends and family for support</li>
                    <li><strong>Remove Temptations:</strong> Throw away cigarettes, lighters, ashtrays</li>
                    <li><strong>Consult Doctor:</strong> Discuss nicotine replacement therapy options</li>
                </ul>
                
                <h4>Nicotine Replacement Therapy (NRT)</h4>
                <ul>
                    <li><strong>Nicotine Patches:</strong> Steady dose throughout the day</li>
                    <li><strong>Nicotine Gum:</strong> For cravings, chew slowly</li>
                    <li><strong>Nicotine Lozenges:</strong> Dissolve slowly in mouth</li>
                    <li><strong>Prescription Medications:</strong> Varenicline (Chantix), Bupropion (Zyban)</li>
                </ul>
                
                <h4>Coping Strategies</h4>
                <ul>
                    <li><strong>Cravings (last 5-10 minutes):</strong> Deep breathing, drink water, chew gum</li>
                    <li><strong>Stress:</strong> Exercise, meditation, talk to someone</li>
                    <li><strong>Social Situations:</strong> Avoid smoking areas, tell friends you've quit</li>
                    <li><strong>After Meals:</strong> Brush teeth, go for a walk</li>
                    <li><strong>Boredom:</strong> Keep hands busy, try a new hobby</li>
                </ul>
                
                <h4>Support Resources</h4>
                <ul>
                    <li><strong>Quitline:</strong> 1-800-QUIT-NOW (free counseling)</li>
                    <li><strong>Apps:</strong> Smoke Free, QuitGuide, Quit Genius</li>
                    <li><strong>Support Groups:</strong> Local or online cessation groups</li>
                    <li><strong>Counseling:</strong> Individual or group therapy</li>
                </ul>
                
                <h4>Dealing with Setbacks</h4>
                <ul>
                    <li>Don't give up if you slip - most people try several times</li>
                    <li>Learn from the experience - identify what triggered the slip</li>
                    <li>Recommit to quitting immediately</li>
                    <li>Seek additional support if needed</li>
                </ul>
            '''
        }
    }
    
    detail = details.get(category, {
        'title': 'Recommendation Details',
        'icon': '💡',
        'content': '<p>Detailed information coming soon.</p>'
    })
    
    return render_template('recommendation_detail.html', 
                         category=category, 
                         level=level,
                         detail=detail)

@app.route('/food-recommendations/<int:level>')
def food_recommendations(level):
    """Display food recommendations page"""
    level = max(1, min(5, level))
    recommendations = get_recommendations(level)
    return render_template('food_recommendations.html', level=level, recommendations=recommendations)

@app.route('/advice/<int:level>')
def advice(level):
    level = max(1, min(5, level))
    recommendations = get_recommendations(level)
    return render_template('advice.html', level=level, recommendations=recommendations)

# -------------------------
if __name__ == "__main__":
    app.run(debug=True, port=5001)