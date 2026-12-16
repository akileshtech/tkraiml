import os
from decimal import Decimal
from flask import Flask, render_template, jsonify
import mysql.connector

app = Flask(__name__)

def get_db_connection():
    return mysql.connector.connect(
        host=os.environ.get("gateway01.ap-northeast-1.prod.aws.tidbcloud.com", "localhost"),
        port=int(os.environ.get("4000", 3306)),
        user=os.environ.get("znnSK3T9bvvYMvQ.root", "root"),
        password=os.environ.get("TPY6vgvAKGEzPYMO", "csmaiml@akhi"),
        database=os.environ.get("tkrec_portal", "tkrec_portal"),
        ssl_disabled=False
    )