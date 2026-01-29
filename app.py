import streamlit as st
import json
import os
import pandas as pd
from datetime import datetime
#import plotly.express as px # Optional: for nicer charts if needed, but we'll use st native charts for simplicity

# --- Configuration ---
st.set_page_config(page_title="Inventory System", layout="wide", page_icon="📦")

# --- Original Class (Adapted for UI) ---
class InventoryManagementSystem:
    def __init__(self, filename='inventory.json'):
        self.filename = filename
        self.inventory = self.load_inventory()
    
    def load_inventory(self):
        if os.path.exists(self.filename):
            with open(self.filename, 'r') as f:
                return json.load(f)
        return {}
    
    def save_inventory(self):
        with open(self.filename, 'w') as f:
            json.dump(self.inventory, f, indent=4)
    
    def add_item(self, item_id, name, quantity, price, category='General'):
        if item_id in self.inventory:
            return False, f"Item {item_id} already exists."
        
        self.inventory[item_id] = {
            'name': name,
            'quantity': quantity,
            'price': price,
            'category': category,
            'date_added': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        self.save_inventory()
        return True, f"Item '{name}' added successfully!"

    def update_item(self, item_id, **kwargs):
        if item_id not in self.inventory:
            return False, "Item not found."
        
        for key, value in kwargs.items():
            if key in ['name', 'quantity', 'price', 'category']:
                self.inventory[item_id][key] = value
        
        self.inventory[item_id]['last_updated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.save_inventory()
        return True, f"Item {item_id} updated successfully!"

    def delete_item(self, item_id):
        if item_id in self.inventory:
            del self.inventory[item_id]
            self.save_inventory()
            return True, "Item deleted successfully!"
        return False, "Item not found."

    def get_dataframe(self):
        """Convert inventory dictionary to Pandas DataFrame for display"""
        if not self.inventory:
            return pd.DataFrame()
        
        # Convert dict to list of dicts with ID included
        data = []
        for item_id, details in self.inventory.items():
            row = details.copy()
            row['id'] = item_id
            data.append(row)
        
        df = pd.DataFrame(data)
        # Reorder columns
        cols = ['id', 'name', 'category', 'quantity', 'price', 'last_updated']
        return df[cols]

# --- Initialize System ---
if 'ims' not in st.session_state:
    st.session_state.ims = InventoryManagementSystem()

ims = st.session_state.ims

# --- Sidebar Navigation ---
st.sidebar.title("📦 Navigation")
menu = st.sidebar.radio("Go to", ["Dashboard", "View Inventory", "Add Item", "Manage Stock", "Update/Delete"])

st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 Quick Stats")
total_items = len(ims.inventory)
total_value = sum(item['quantity'] * item['price'] for item in ims.inventory.values())
st.sidebar.metric("Total Items", total_items)
st.sidebar.metric("Total Value", f"${total_value:,.2f}")

# --- Main Pages ---

# 1. DASHBOARD
if menu == "Dashboard":
    st.title("📊 Inventory Dashboard")
    
    if not ims.inventory:
        st.info("Inventory is empty. Go to 'Add Item' to get started.")
    else:
        # Top Metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Unique Products", len(ims.inventory))
        with col2:
            low_stock_count = len([i for i in ims.inventory.values() if i['quantity'] < 10])
            st.metric("Low Stock Items (<10)", low_stock_count, delta_color="inverse")
        with col3:
            most_expensive = max(ims.inventory.values(), key=lambda x: x['price'])
            st.metric("Highest Priced", f"${most_expensive['price']}", most_expensive['name'])

        # Charts
        st.subheader("Inventory Analytics")
        df = ims.get_dataframe()
        
        c1, c2 = st.columns(2)
        with c1:
            st.caption("Stock Levels by Item")
            st.bar_chart(df.set_index('name')['quantity'])
        
        with c2:
            st.caption("Inventory Value by Category")
            if 'category' in df.columns:
                # Calculate value per row
                df['total_val'] = df['quantity'] * df['price']
                cat_data = df.groupby('category')['total_val'].sum()
                st.bar_chart(cat_data)

# 2. VIEW INVENTORY
elif menu == "View Inventory":
    st.title("📦 View Inventory")
    
    # Search Filter
    search_term = st.text_input("🔍 Search by Name or Category", "")
    
    df = ims.get_dataframe()
    if not df.empty:
        if search_term:
            df = df[df['name'].str.contains(search_term, case=False) | df['category'].str.contains(search_term, case=False)]
        
        # Interactive Table
        st.dataframe(
            df, 
            use_container_width=True,
            column_config={
                "price": st.column_config.NumberColumn("Price", format="$%.2f"),
                "last_updated": st.column_config.DatetimeColumn("Last Updated", format="D MMM YYYY, h:mm a")
            }
        )
    else:
        st.info("No items found.")

# 3. ADD ITEM
elif menu == "Add Item":
    st.title("➕ Add New Item")
    
    with st.form("add_item_form"):
        col1, col2 = st.columns(2)
        with col1:
            item_id = st.text_input("Item ID (Unique)")
            name = st.text_input("Item Name")
            category = st.selectbox("Category", ["General", "Electronics", "Clothing", "Food", "Other"])
        with col2:
            quantity = st.number_input("Quantity", min_value=0, step=1)
            price = st.number_input("Price ($)", min_value=0.0, step=0.01)
            
        submitted = st.form_submit_button("Add Item")
        
        if submitted:
            if item_id and name:
                success, msg = ims.add_item(item_id, name, quantity, price, category)
                if success:
                    st.success(msg)
                else:
                    st.error(msg)
            else:
                st.warning("Please fill in ID and Name.")

# 4. MANAGE STOCK
elif menu == "Manage Stock":
    st.title("📉 Manage Stock Levels")
    
    if not ims.inventory:
        st.warning("No items in inventory.")
    else:
        item_id = st.selectbox("Select Item", options=ims.inventory.keys(), format_func=lambda x: f"{x} - {ims.inventory[x]['name']}")
        current_qty = ims.inventory[item_id]['quantity']
        
        st.info(f"Current Stock: **{current_qty}**")
        
        col1, col2 = st.columns(2)
        with col1:
            add_qty = st.number_input("Add Stock Amount", min_value=0, step=1, key="add")
            if st.button("Add Stock"):
                new_qty = current_qty + add_qty
                ims.update_item(item_id, quantity=new_qty)
                st.success(f"Added {add_qty}. New total: {new_qty}")
                st.rerun()

        with col2:
            rem_qty = st.number_input("Remove Stock Amount", min_value=0, step=1, key="rem")
            if st.button("Remove Stock"):
                if current_qty >= rem_qty:
                    new_qty = current_qty - rem_qty
                    ims.update_item(item_id, quantity=new_qty)
                    st.success(f"Removed {rem_qty}. New total: {new_qty}")
                    st.rerun()
                else:
                    st.error("Insufficient stock!")

# 5. UPDATE / DELETE
elif menu == "Update/Delete":
    st.title("✏️ Update or Delete Items")
    
    if not ims.inventory:
        st.warning("No items to manage.")
    else:
        item_id = st.selectbox("Select Item to Edit", options=ims.inventory.keys(), format_func=lambda x: f"{x} - {ims.inventory[x]['name']}")
        item = ims.inventory[item_id]
        
        tab1, tab2 = st.tabs(["Update Details", "Delete Item"])
        
        with tab1:
            with st.form("update_form"):
                new_name = st.text_input("Name", value=item['name'])
                new_price = st.number_input("Price", value=float(item['price']))
                new_cat = st.text_input("Category", value=item['category'])
                
                if st.form_submit_button("Update Details"):
                    ims.update_item(item_id, name=new_name, price=new_price, category=new_cat)
                    st.success("Item updated!")
                    st.rerun()
        
        with tab2:
            st.warning("⚠️ This action cannot be undone.")
            if st.button("DELETE ITEM PERMANENTLY", type="primary"):
                ims.delete_item(item_id)
                st.error(f"Item {item_id} deleted.")
                st.rerun()