from flask import Flask,request, jsonify
import json

app = Flask(__name__)
with open('data/customer.json') as f:
        data = json.load(f)

# health check
@app.route('/',methods=['GET'])
def home():
    return jsonify('welcome to the app')

@app.route('/data', methods=['GET'])
def get_data():
    with open('data/customer.json') as f:
        data = json.load(f)
    return jsonify(data)

@app.route('/api/customers',methods=['GET'])
def get_customers():
    page = request.args.get('page',default=1,type=int)
    limit = request.args.get('limit',default=1,type=int)
    cust_id = request.args.get('id',type=int)

    if cust_id:
        cust_data = [d for d in data if  d["customer_id"]==cust_id]

        if len(cust_data)==0:
            return jsonify({"message":"no users found"}), 404
        
        response= {
            "data": cust_data[0],
            "total": len(data), 
            "page": page, 
            "limit": limit
        }
        return jsonify(response)
    else:
        start = (page-1)*limit
        end = start+limit

        paginated_data = data[start:end]

        response= {
            "data": paginated_data, 
            "total": len(data), 
            "page": page, 
            "limit": limit,
            "has_more":end<len(data)
        }
        return jsonify(response)


if __name__ == '__main__':
    app.run(host="0.0.0.0",port=5000, debug=True)