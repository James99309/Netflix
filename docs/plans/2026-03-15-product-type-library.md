# 产品类型库 (Product Type Library) Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a Product Type Library management page that serves as a global dictionary for device models, replacing the hardcoded device types with database-driven product catalog.

**Architecture:** New `ProductType` model in `app.py` with full CRUD API. New `demo-product-types.html` page following the existing design system. Device form updated to cascade: select product type → auto-fill model/brand. Sidebar updated across all pages to add "系统设置" section.

**Tech Stack:** Flask + SQLAlchemy (backend), Vanilla JS + HTML (frontend), existing design system tokens.

---

### Task 1: Backend — ProductType Model + Auto-migration

**Files:**
- Modify: `/Users/nijie/Documents/Netflex/app.py` (lines 126-161, model section + create_app auto-migrate)

**Step 1: Add ProductType model after the Personnel class (before Device class)**

Add at line 127 (before `class Device`):

```python
class ProductType(db.Model):
    __tablename__ = 'product_types'

    id = db.Column(db.Integer, primary_key=True)
    product_type = db.Column(db.String(50), nullable=False)       # 设备类型: 信道机/近端机/远端机/对讲机/智能座充
    name = db.Column(db.String(100), nullable=False)              # 产品名称: Mark1000 MAX
    model = db.Column(db.String(100))                             # 产品型号: SLR5300
    brand = db.Column(db.String(100))                             # 产品品牌: 和源通信
    mn = db.Column(db.String(100))                                # 产品MN
    spec = db.Column(db.Text)                                     # 产品规格
    description = db.Column(db.Text)                              # 产品描述
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'product_type': self.product_type,
            'name': self.name,
            'model': self.model,
            'brand': self.brand,
            'mn': self.mn,
            'spec': self.spec,
            'description': self.description,
        }
```

**Step 2: Add auto-migration in `create_app()`**

In the auto-migrate section (after the `boundary_polygon` migration around line 183), add:

```python
        if not insp.has_table('product_types'):
            ProductType.__table__.create(db.engine)
```

**Step 3: Verify — restart server and check table created**

```bash
cd /Users/nijie/Documents/Netflex && python -c "
from app import create_app, db
app = create_app()
with app.app_context():
    from sqlalchemy import inspect
    insp = inspect(db.engine)
    print('product_types table exists:', insp.has_table('product_types'))
"
```

Expected: `product_types table exists: True`

**Step 4: Commit**

```bash
git add app.py
git commit -m "feat: add ProductType model with auto-migration"
```

---

### Task 2: Backend — ProductType CRUD API Endpoints

**Files:**
- Modify: `/Users/nijie/Documents/Netflex/app.py` (add routes in `register_routes`)

**Step 1: Add ProductType API routes after the Devices section (~line 489)**

```python
    # ── Product Types ─────────────────────────────────────────────────

    @app.route('/api/product-types', methods=['GET'])
    def list_product_types():
        q = ProductType.query
        if request.args.get('product_type'):
            q = q.filter_by(product_type=request.args['product_type'])
        if request.args.get('brand'):
            q = q.filter(ProductType.brand.ilike(f"%{request.args['brand']}%"))
        if request.args.get('q'):
            search = f"%{request.args['q']}%"
            q = q.filter(
                db.or_(
                    ProductType.name.ilike(search),
                    ProductType.model.ilike(search),
                    ProductType.mn.ilike(search),
                    ProductType.brand.ilike(search),
                )
            )
        return jsonify([p.to_dict() for p in q.order_by(ProductType.id).all()])

    @app.route('/api/product-types', methods=['POST'])
    def create_product_type():
        data = request.get_json()
        pt = ProductType(
            product_type=data['product_type'],
            name=data['name'],
            model=data.get('model'),
            brand=data.get('brand'),
            mn=data.get('mn'),
            spec=data.get('spec'),
            description=data.get('description'),
        )
        db.session.add(pt)
        db.session.commit()
        return jsonify(pt.to_dict()), 201

    @app.route('/api/product-types/<int:pt_id>', methods=['PUT'])
    def update_product_type(pt_id):
        pt = ProductType.query.get_or_404(pt_id)
        data = request.get_json()
        for key in ('product_type', 'name', 'model', 'brand', 'mn', 'spec', 'description'):
            if key in data:
                setattr(pt, key, data[key])
        db.session.commit()
        return jsonify(pt.to_dict())

    @app.route('/api/product-types/<int:pt_id>', methods=['DELETE'])
    def delete_product_type(pt_id):
        pt = ProductType.query.get_or_404(pt_id)
        db.session.delete(pt)
        db.session.commit()
        return jsonify({'ok': True})
```

**Step 2: Verify — test API with curl**

```bash
# Create
curl -s -X POST http://localhost:5001/api/product-types \
  -H 'Content-Type: application/json' \
  -d '{"product_type":"信道机","name":"Mark1000 MAX","model":"SLR5300","brand":"和源通信","mn":"HYPSM400"}' | python -m json.tool

# List
curl -s http://localhost:5001/api/product-types | python -m json.tool

# List filtered
curl -s 'http://localhost:5001/api/product-types?product_type=信道机' | python -m json.tool
```

**Step 3: Commit**

```bash
git add app.py
git commit -m "feat: add ProductType CRUD API endpoints"
```

---

### Task 3: Backend — Seed Demo Product Types

**Files:**
- Modify: `/Users/nijie/Documents/Netflex/app.py` (`_seed_demo_data` function)

**Step 1: Add product type seed data in `_seed_demo_data()` before the Device section**

Insert before `# ── Devices ──`:

```python
    # ── Product Types ──
    pt1 = ProductType(product_type='信道机', name='Mark1000 MAX', model='SLR5300', brand='和源通信', mn='HYPSM400')
    pt2 = ProductType(product_type='近端机', name='IntelliRepeater 200', model='RFS-400 LT', brand='和源通信', mn='HYR2SI400')
    pt3 = ProductType(product_type='远端机', name='IntelliRepeater 300R', model='RFT-BD4410 LT', brand='和源通信', mn='HYR3SI400')
    pt4 = ProductType(product_type='对讲机', name='PNR2000', model='PNR2000', brand='和源通信', mn='HYTD4MA')
    pt5 = ProductType(product_type='智能座充', name='SmartCharger S6', model='SC-S6', brand='和源通信', mn='HYSC600')
    pt6 = ProductType(product_type='信道机', name='Mark2000', model='SLR8000', brand='和源通信', mn='HYPSM800')
    db.session.add_all([pt1, pt2, pt3, pt4, pt5, pt6])
    db.session.flush()
```

**Step 2: Commit**

```bash
git add app.py
git commit -m "feat: add product type seed data"
```

---

### Task 4: Frontend — Product Type Library Page

**Files:**
- Create: `/Users/nijie/Documents/Netflex/demo-product-types.html`

**Step 1: Create the page**

Copy the overall structure from `demo-device-list.html` (design tokens, topnav, sidebar, table pattern, modal, toast, confirm dialog). Key differences:

- Page title: `产品列表`
- Sidebar: Add "系统设置" group with "产品类型库" as active item
- Table columns: 序号 | 产品名称 | 产品型号 | 产品品牌 | 产品MN | 设备类型 | 操作
- Type tabs: filter by `product_type` (全部/信道机/近端机/远端机/对讲机/智能座充)
- Search bar: search by name/model/MN/brand
- Modal form fields:
  - 产品类型 (select: 信道机/近端机/远端机/对讲机/智能座充)
  - 产品名称 (text input)
  - 产品型号 (text input)
  - 产品品牌 (text input)
  - 产品MN (text input)
  - 产品规格 (textarea)
  - 产品描述 (textarea)

**Step 2: JavaScript data layer**

```javascript
const PRODUCT_TYPE_CATEGORIES = ['全部', '信道机', '近端机', '远端机', '对讲机', '智能座充'];
let allProducts = [];
let activeTypeFilter = '全部';
let searchQuery = '';

async function loadProducts() {
  let url = '/api/product-types';
  const params = [];
  if (activeTypeFilter !== '全部') params.push(`product_type=${encodeURIComponent(activeTypeFilter)}`);
  if (searchQuery) params.push(`q=${encodeURIComponent(searchQuery)}`);
  if (params.length) url += '?' + params.join('&');
  const res = await fetch(url);
  allProducts = await res.json();
  renderTabs();
  renderTable();
}
```

**Step 3: Verify — open page in browser**

Navigate to `http://localhost:5001/demo-product-types.html`
Expected: Page loads with design system styling, empty table or seeded data, tabs work, CRUD works.

**Step 4: Commit**

```bash
git add demo-product-types.html
git commit -m "feat: add product type library management page"
```

---

### Task 5: Frontend — Update Sidebar Navigation (All Pages)

**Files:**
- Modify: `/Users/nijie/Documents/Netflex/demo-device-list.html` (sidebar section ~line 660-686)
- Modify: `/Users/nijie/Documents/Netflex/demo-map-management.html` (sidebar section)
- Modify: `/Users/nijie/Documents/Netflex/demo-map.html` (if it has sidebar)

**Step 1: Add "系统设置" section to sidebar in each page**

After the "项目管理" sidebar group, add:

```html
  <div class="sidebar-group">
    <div class="sidebar-group-title">系统设置</div>
    <a class="sidebar-item" href="demo-product-types.html">
      <i data-lucide="package" class="sidebar-icon"></i>产品类型库
    </a>
  </div>
```

**Step 2: Verify — check sidebar appears on all management pages**

**Step 3: Commit**

```bash
git add demo-device-list.html demo-map-management.html
git commit -m "feat: add product type library to sidebar navigation"
```

---

### Task 6: Frontend — Update Device Form to Reference Product Types

**Files:**
- Modify: `/Users/nijie/Documents/Netflex/demo-device-list.html` (modal + JS)

**Step 1: Add product type data loading**

Add to JS:

```javascript
let cachedProductTypes = [];

async function loadProductTypes() {
  const res = await fetch('/api/product-types');
  cachedProductTypes = await res.json();
}
```

Call `loadProductTypes()` in the init section alongside `loadDevices()` and `loadAreas()`.

**Step 2: Update device modal — add model/brand fields and cascade logic**

Replace the static `<select>` for device type with a dynamic one. Add product model dropdown that filters based on selected type:

```html
<div class="form-group">
  <label class="form-label">设备类型</label>
  <select class="form-select" id="deviceTypeInput" onchange="onDeviceTypeChange()">
    <option value="信道机">信道机</option>
    <option value="近端机">近端机</option>
    <option value="远端机">远端机</option>
    <option value="对讲机">对讲机</option>
    <option value="智能座充">智能座充</option>
  </select>
</div>
<div class="form-group">
  <label class="form-label">产品型号 <span style="font-weight:400;color:var(--text-3)">（来自产品类型库）</span></label>
  <select class="form-select" id="deviceModelInput">
    <option value="">— 不指定 —</option>
  </select>
</div>
```

**Step 3: Add cascade JS logic**

```javascript
function onDeviceTypeChange() {
  const type = document.getElementById('deviceTypeInput').value;
  const modelSelect = document.getElementById('deviceModelInput');
  const filtered = cachedProductTypes.filter(p => p.product_type === type);
  modelSelect.innerHTML = '<option value="">— 不指定 —</option>' +
    filtered.map(p => `<option value="${p.id}">${p.name} (${p.model || ''}) — ${p.brand || ''}</option>`).join('');
}
```

**Step 4: Update table to show model/brand columns**

Add "产品型号" and "品牌" columns to the device table. Update `renderTable()` to display product info from cached product types.

**Step 5: Verify — create a device, select type, see model dropdown populate**

**Step 6: Commit**

```bash
git add demo-device-list.html
git commit -m "feat: device form cascades product model from product type library"
```

---

### Task 7: Backend — Link Device to ProductType (optional FK)

**Files:**
- Modify: `/Users/nijie/Documents/Netflex/app.py` (Device model + API)

**Step 1: Add `product_type_id` FK to Device model**

```python
product_type_id = db.Column(db.Integer, db.ForeignKey('product_types.id', ondelete='SET NULL'))
```

**Step 2: Update Device.to_dict() to include product info**

```python
def to_dict(self):
    d = { ... existing fields ... }
    d['product_type_id'] = self.product_type_id
    if self.product_type_id:
        pt = ProductType.query.get(self.product_type_id)
        if pt:
            d['product_model'] = pt.model
            d['product_brand'] = pt.brand
            d['product_name'] = pt.name
    return d
```

**Step 3: Update create/update device API to accept `product_type_id`**

In `create_device()`:
```python
product_type_id=data.get('product_type_id'),
```

In `update_device()`:
```python
if 'product_type_id' in data:
    d.product_type_id = data['product_type_id']
```

**Step 4: Add auto-migration for the new column**

```python
if insp.has_table('devices'):
    cols = [c['name'] for c in insp.get_columns('devices')]
    if 'product_type_id' not in cols:
        db.session.execute(text('ALTER TABLE devices ADD COLUMN product_type_id INTEGER REFERENCES product_types(id) ON DELETE SET NULL'))
        db.session.commit()
```

**Step 5: Verify**

```bash
curl -s -X POST http://localhost:5001/api/devices \
  -H 'Content-Type: application/json' \
  -d '{"name":"Test","type":"信道机","product_type_id":1}' | python -m json.tool
```

Expected: Response includes `product_model`, `product_brand`, `product_name` fields.

**Step 6: Commit**

```bash
git add app.py
git commit -m "feat: link Device to ProductType with optional FK"
```

---

### Task 8: Frontend — Update Device Form to Send product_type_id

**Files:**
- Modify: `/Users/nijie/Documents/Netflex/demo-device-list.html`

**Step 1: Update `submitDevice()` to include `product_type_id`**

```javascript
const productTypeId = document.getElementById('deviceModelInput').value;
const payload = {
  name,
  type: document.getElementById('deviceTypeInput').value,
  status: document.getElementById('deviceStatusInput').value,
  location_desc: document.getElementById('deviceLocationInput').value.trim() || null,
  product_type_id: productTypeId ? parseInt(productTypeId) : null,
};
```

**Step 2: Update `openDeviceModal()` to pre-select product model when editing**

```javascript
if (device && device.product_type_id) {
  onDeviceTypeChange();
  document.getElementById('deviceModelInput').value = device.product_type_id;
}
```

**Step 3: Update table columns to show product info**

Add columns: 产品型号 | 品牌 to table header and row template. Use `d.product_model` and `d.product_brand` from the API response.

**Step 4: Verify — full round-trip: create device with product model, see it in table**

**Step 5: Commit**

```bash
git add demo-device-list.html
git commit -m "feat: device list shows product model/brand from product type library"
```
