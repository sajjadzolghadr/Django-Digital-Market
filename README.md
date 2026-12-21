# 🛒 Django Digital Marketplace

A full-featured digital marketplace web application built with **Python and Django**. The platform allows sellers to manage digital products, inventory, discounts, and coupons, while customers can browse products, shop, place orders, and download purchased digital files.

\<p align="center">   \<a href="[https://github.com/sajjadzolghadr/Django-Digital-Market](https://github.com/sajjadzolghadr/Django-Digital-Market)">     \<img src="[https://img.shields.io/badge/GitHub-Repository-black?logo=github](https://img.shields.io/badge/GitHub-Repository-black?logo=github)" alt="GitHub Repository">   \</a>   \<img src="[https://img.shields.io/badge/Python-3.x-blue?logo=python](https://img.shields.io/badge/Python-3.x-blue?logo=python)" alt="Python">   \<img src="[https://img.shields.io/badge/Django-Framework-green?logo=django](https://img.shields.io/badge/Django-Framework-green?logo=django)" alt="Django">   \<img src="[https://img.shields.io/badge/Bootstrap-5-purple?logo=bootstrap](https://img.shields.io/badge/Bootstrap-5-purple?logo=bootstrap)" alt="Bootstrap"> \</p>

## ✨ Features

### 👤 Authentication & User Roles

- User registration and login.
- Role-based access control.
- Separate Seller and Customer functionality.

### 🏪 Seller Features

- Create, update, and delete products.
- Upload product images and digital files.
- Manage product prices and stock quantities.
- Set percentage-based product discounts.
- Create and manage product categories.
- Create, edit, and delete discount coupons.
- Activate and deactivate coupons.
- View personal coupons.

### 🛍️ Customer Features

- Browse and search products.
- View product details and images.
- Add products to the shopping cart.
- Increase and decrease product quantities.
- View discounted prices.
- Apply coupon codes during checkout.
- Place orders and view order history.
- Pay for orders.
- Download purchased digital products.
- Submit product reviews after purchasing.

### 🛒 Shopping Cart & Order Management

- Stock availability validation.
- Dynamic quantity management.
- Automatic subtotal and total calculations.
- Product-level discounts.
- Coupon-based discounts.
- Order history and detailed order summaries.
- Protection against deleting paid orders.

### 🎟️ Coupon System

- Percentage-based discount coupons.
- Start and expiration dates.
- Coupon validity validation.
- One-time coupon usage per customer.
- Seller-specific coupon management.

### 🔔 Notifications

- Order creation notifications.
- Payment notifications.
- Low-stock alerts.

## 🛠️ Technologies Used

| Technology   | Purpose               |
| ------------ | --------------------- |
| Python       | Backend programming   |
| Django       | Web framework         |
| SQLite       | Database              |
| HTML5        | Page structure        |
| CSS3         | Styling               |
| Bootstrap    | Responsive UI         |
| JavaScript   | Frontend interactions |
| Font Awesome | Icons                 |
| Pillow       | Image processing      |

## 📂 Project Structure

```text
Django-Digital-Market/
│
├── mysite/
│   ├── myapp/
│   │   ├── migrations/
│   │   ├── templates/
│   │   │   └── myapp/
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── forms.py
│   │   ├── urls.py
│   │   └── ...
│   │
│   ├── mysite/
│   ├── manage.py
│   └── ...
│
├── requirements.txt
├── .gitignore
└── README.md
```

## 🚀 Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/sajjadzolghadr/Django-Digital-Market.git
cd Django-Digital-Market
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

**Windows:**

```bash
venv\Scripts\activate
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Navigate to the Django project

```bash
cd mysite
```

### 6. Apply database migrations

```bash
python manage.py migrate
```

### 7. Create a superuser

```bash
python manage.py createsuperuser
```

### 8. Run the development server

```bash
python manage.py runserver
```

Open your browser:

```text
http://127.0.0.1:8000/
```

## 🔐 User Roles

| Role     | Permissions                                                                    |
| -------- | ------------------------------------------------------------------------------ |
| Seller   | Manage products, categories, inventory, discounts, and coupons                 |
| Customer | Browse products, manage cart, place orders, pay, review, and download products |

## 🔮 Future Improvements

- Online payment gateway integration.
- Advanced product filtering and search.
- Seller dashboard and sales analytics.
- Enhanced order tracking.
- Product recommendation system.

## 👨‍💻 Author

**Sajjad Zolghadr**

GitHub: [@sajjadzolghadr](https://github.com/sajjadzolghadr)

## ⭐ Support

If you find this project useful, consider giving it a star on GitHub!

[View Django Digital Marketplace Repository](https://github.com/sajjadzolghadr/Django-Digital-Market)
