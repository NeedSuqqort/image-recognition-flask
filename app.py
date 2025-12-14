from flask import Flask, request, render_template, send_from_directory
from flask_cors import CORS
from datetime import datetime
import os
import glob
import torch
import numpy as np
from PIL import Image
from transformers import pipeline, AutoImageProcessor, ViTForImageClassification

app = Flask(__name__)
CORS(app)

MAX_IMAGES_TO_STORE = 5
UPLOAD_FOLDER = 'uploads/'
app.config['MODEL'] = "google/vit-base-patch16-224"

start = datetime.now()
print("Setting up the app...")

device = "cuda" if torch.cuda.is_available() else "cpu"
image_processor = AutoImageProcessor.from_pretrained("google/vit-base-patch16-224",use_fast=True,device=device)
image_to_text_model = pipeline("image-to-text", model="Salesforce/blip-image-captioning-base",use_fast=True, device=device)
model = ViTForImageClassification.from_pretrained("google/vit-base-patch16-224").to(device)
end = datetime.now()

print(f"Model loaded in {(end-start).total_seconds()} seconds")

@app.context_processor
def inject_url_path():
    return dict(model=app.config['MODEL'])

@app.route('/',methods=['GET','POST'])
def main():
    return render_template('index.html')

@app.route('/uploads/<path:filename>',methods=['GET'])
def get_image(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/recognize', methods=['POST'])
def recognize():
    try:
        file = request.files['file']
        if not (file.filename.endswith('.jpg') or file.filename.endswith('.jpeg') or file.filename.endswith('.png')):
            return render_template('error.html', reason="Invalid file type. Please upload a .jpg, .jpeg, or .png file.")
        
        if not os.path.exists(UPLOAD_FOLDER):
            os.makedirs(UPLOAD_FOLDER)

        file_name = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(file_name)

        start = datetime.now()
        res = predict_class(file_name)
        end = datetime.now()

        caption_start = datetime.now()
        texts = get_image_captions(file_name)
        caption_end = datetime.now()
        caption_time = (caption_end - caption_start).total_seconds()
        
        if res is None:
            return render_template('error.html', reason="Error in image recognition service. Make sure the service is running or restart it.")

        diff = end - start
        cleanup_old_images()

        if res:
            return render_template('result.html', result=res, time_elapsed=diff.total_seconds(), image_path=file_name, caption=texts, caption_time=caption_time)
        else:
            return render_template('result.html', result="The model could not identify the image.", time_elapsed=diff.total_seconds(), image_path=file_name, caption=texts, caption_time=caption_time)
    
    except KeyError:
        return render_template('error.html', reason="Please upload a file.")
    except Exception as e:
        return  render_template('error.html', reason=e)

def cleanup_old_images():
    files = glob.glob(os.path.join(UPLOAD_FOLDER, '*'))
    if len(files) > MAX_IMAGES_TO_STORE:
        files.sort(key=os.path.getmtime)
        for f in files[:-MAX_IMAGES_TO_STORE]:
            try:
                os.remove(f)
            except Exception as e:
                print(f"Error deleting file {f}: {e}")

def predict_class(path):
    try:
        image = Image.open(path)
        if image.mode != 'RGB':
            image = image.convert('RGB')

        inputs = image_processor(image, return_tensors="pt").to(device)
        with torch.no_grad():
            logits = model(**inputs).logits
        
        logits = torch.nn.functional.softmax(logits,dim=-1)
        topk_scores, topk_idx = logits.topk(5,dim=-1)
        return [dict(label=model.config.id2label[idx.item()], score=str(np.round(s.item()*100,2))+"%") for idx, s in zip(topk_idx.squeeze(),topk_scores.squeeze())]
    
    except FileNotFoundError:
        return render_template('error.html', reason='Could not find your uploaded image. Please try again.')
    except Exception as e:
        return None

def get_image_captions(path):
    try:
        res = image_to_text_model(path)
        print(res)
        return res[0]['generated_text']
    except:
        return None

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)