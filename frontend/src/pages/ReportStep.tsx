import { useEffect, useState, useMemo, useRef } from 'react';
import { Modal, Pagination, TextInput, Tabs, NumberInput, Button } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { useParams } from 'react-router-dom';
import { AreaChart, DonutChart } from '@mantine/charts';
import { IconCoin, IconTrendingDown, IconAd, IconCash, IconSearch, IconShoppingCart, IconChartBar, IconFilter, IconDownload, IconUpload, IconInfoCircle } from '@tabler/icons-react';
import { api } from '../api';

interface Item {
    product_name: string;
    variation_name: string;
    deal_price: number;
    quantity: number;
    item_total: number;
    allocated_fee?: number; // Added
    total_fee?: number;     // Added
    item_cost?: number;     // Added
    net_profit?: number;    // Added
}

interface GroupedOrder {
    order_id: string;
    tracking_number: string;
    order_status: string;
    order_creation_date: string;
    total_revenue: number;
    total_fees: number;
    net_revenue: number;
    total_cost?: number; // Added
    profit?: number;    // Added
    items: Item[];
}

interface AdsDetail {
    campaign_name: string;
    normalized_name: string;
    expense: number;
    gmv: number;
    clicks: number;
    impressions: number;
    orders_count: number;
    product_revenue: number;
    product_fees: number;
    product_net: number;
    quantity_sold?: number;
    avg_price?: number;
    orders_total?: number;
}

interface ReportData {
    shop_name: string;
    total_revenue: number;
    total_orders: number;
    details: GroupedOrder[];
    ads_details: AdsDetail[];
    total_ads_expense: number;
    total_ads_gmv: number;
    total_balance_amount: number;
    total_fixed_fee: number;
    total_service_fee: number;
    total_payment_fee: number;
    total_fees: number;
    net_revenue: number;
    gross_profit?: number;
}

import { useLocation, Navigate } from 'react-router-dom';

export function ReportStep() {
    // Stateless Modification: Remove sessionId and API fetching
    const location = useLocation();
    const stateData = location.state?.reportData;

    // Use local state for products/costs as they are transient
    const [products, setProducts] = useState<any[]>(stateData?.products || []);

    // Redirect if no data (refresh or direct access)
    if (!stateData) {
        return <Navigate to="/" replace />;
    }

    // Redirect if no data (refresh or direct access)
    if (!stateData) {
        return <Navigate to="/" replace />;
    }

    // Real-time Calculation of Report Data based on Cost Input
    const data = useMemo(() => {
        if (!stateData) return null;

        // 1. Create a Cost Map for fast lookup
        // Key: "product_name|variation_name" (Handle null variation carefully)
        const costMap = new Map<string, number>();
        products.forEach(p => {
            const key = `${p.product_name}|${p.variation_name || ''}`;
            costMap.set(key, p.cost || 0);
        });

        // 2. Clone and Recalculate Orders
        let newTotalCost = 0;
        let newNetRevenue = 0;

        // Deep clone details to avoid mutating original state references if strictly needed, 
        // but since we are replacing the whole object, map is sufficient.
        const newDetails = stateData.details.map(order => {
            let orderTotalCost = 0;

            const newItems = order.items.map(item => {
                const key = `${item.product_name}|${item.variation_name || ''}`;
                const unitCost = costMap.get(key) || 0;
                const itemCost = unitCost * item.quantity;

                orderTotalCost += itemCost;

                // Recalculate item profit (Net = Total - Fees - Cost)
                // Note: item.total_fee and item.item_total should be pre-calculated or available
                // If Item doesn't have total_fee, we assume allocated_fee?
                // data.details source has these fields from backend.
                const profit = item.item_total - (item.total_fee || 0) - itemCost;

                return {
                    ...item,
                    item_cost: itemCost,
                    net_profit: profit
                };
            });

            // Order Profit = Revenue - Fees - Cost
            // Note: Use order.total_revenue and order.total_fees which are stable
            const orderProfit = order.net_revenue - orderTotalCost; // net_revenue is (rev - fees)

            newTotalCost += orderTotalCost;
            return {
                ...order,
                items: newItems,
                total_cost: orderTotalCost,
                profit: orderProfit
            };
        });

        // 3. Recalculate Global Stats
        // Net Revenue in Global Header = Total Rev - Fees - Ads - Cost
        // But `net_revenue` field in ReportData type usually means "Revenue - Fees - Ads". 
        // Gross Profit usually means "Revenue - COGS".
        // Let's align with Backend logic (Step 265 main.py):
        // "net_revenue": clean(total_revenue - global_stats["platform_fee"] - total_ads_expense),
        // "gross_profit": clean(total_net_profit) -> which is Final Profit actually?
        // Let's check logic:
        // Profit = Net Revenue - Cost.
        // Wait, Header component uses `net_revenue` and `gross_profit`.
        // Let's see ReportStep rendering (around line 220, not shown in recent views but standard):
        // Usually: "Lợi nhuận ròng" is the final line.

        const finalProfit = stateData.net_revenue - newTotalCost; // Using pre-calculated Net Rev (Rev - Fees - Ads) - New Cost

        // 4. Recalculate Ads (Best Effort)
        // AdsDetail has "product_net" = revenue - fees - expense - cost.
        // We need to determine "cost" for the Ad.
        // Since Ads don't specify variation, we can try to find an average or min, OR just ignore Cost update for Ads view if too complex.
        // However, user said "Apply to report" so Ads Profit should ideally also update.
        // Let's use the cost of the first variation found or average? 
        // Better: Sum costs of all orders linked to this ad? No, link is weak.
        // Let's iterate valid products and match by Name.
        const newAdsDetails = stateData.ads_details.map(ad => {
            // Find products matching ad.normalized_name
            // Since we don't know quantity distribution per variation for Ads, 
            // we assume a standard cost if single variation, or just sum up if we knew.
            // Fallback: Use the cost of the product with empty variation if exists, or average.
            // For now, let's look for exact name match in products list.

            // Filter products that match name
            const matchedProducts = products.filter(p => p.product_name === ad.normalized_name);
            if (matchedProducts.length === 0) return ad;

            // Calculate average unit cost (simple avg)
            const avgCost = matchedProducts.reduce((sum, p) => sum + (p.cost || 0), 0) / matchedProducts.length;

            // This is an ESTIMATE because we don't know which variation got clicked.
            // But it's better than 0.
            const adTotalCost = (ad.quantity_sold || 0) * avgCost;
            const adNet = ad.product_revenue - ad.product_fees - ad.expense - adTotalCost;

            return {
                ...ad,
                product_net: adNet
            };
        });

        return {
            ...stateData,
            details: newDetails,
            ads_details: newAdsDetails,
            total_cost: newTotalCost,
            gross_profit: finalProfit, // Displayed as "Loi nhuan rong"? 
            // In Header: "Lợi nhuận ròng" uses `gross_profit` field usually?
            // Let's check Header rendering later. Assuming gross_profit is the final profit field.
        };
    }, [stateData, products]); // Recalculate when products (costs) change

    // ... Rest of the state hooks ...
    const [orderOpened, { open: openOrder, close: closeOrder }] = useDisclosure(false);
    const [productOpened, { open: openProduct, close: closeProduct }] = useDisclosure(false);
    const [selectedOrder, setSelectedOrder] = useState<GroupedOrder | null>(null);
    const [selectedProduct, setSelectedProduct] = useState<AdsDetail | null>(null);
    const [activePage, setPage] = useState(1);
    const [search, setSearch] = useState('');
    const [adsSearch, setAdsSearch] = useState('');
    const itemsPerPage = 10;
    const [activeTab, setActiveTab] = useState<string | null>('orders');
    const fileInputRef = useRef<HTMLInputElement>(null);

    // No useEffect for API fetching needed anymore

    // Update Cost now updates LOCAL STATE only
    const handleUpdateCost = (product_name: string, variation_name: string | null, cost: number) => {
        // Update local products list immediately
        setProducts(prev => prev.map(p =>
            (p.product_name === product_name && p.variation_name === variation_name)
                ? { ...p, cost } : p
        ));
    };

    const handleExportCosts = () => {
        const dataStr = JSON.stringify(products, null, 2);
        const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);
        const date = new Date().toISOString().split('T')[0];
        const exportFileDefaultName = `product_costs_${date}.json`;

        const linkElement = document.createElement('a');
        linkElement.setAttribute('href', dataUri);
        linkElement.setAttribute('download', exportFileDefaultName);
        linkElement.click();
    };

    const handleImportCosts = (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = async (e) => {
            try {
                const content = e.target?.result as string;
                const importedData = JSON.parse(content);

                if (Array.isArray(importedData)) {
                    // Expecting array of { product_name, variation_name, cost }
                    // Create a map for faster lookup
                    const costMap = new Map();
                    importedData.forEach(item => {
                        const key = `${item.product_name}|${item.variation_name || ''}`;
                        costMap.set(key, item.cost);
                    });

                    // Update products state locally
                    setProducts(prev => prev.map(p => {
                        const key = `${p.product_name}|${p.variation_name || ''}`;
                        if (costMap.has(key)) {
                            return { ...p, cost: costMap.get(key) };
                        }
                        return p;
                    }));
                    alert(`Đã nhập giá vốn cho ${costMap.size} sản phẩm.`);
                }
            } catch (error) {
                console.error("Import Error", error);
                alert("File không hợp lệ");
            }
            // Reset file input
            if (fileInputRef.current) fileInputRef.current.value = "";
        };
        reader.readAsText(file);
    };

    const formatStatus = (status: string) => {
        if (!status) return "N/A";
        if (status.includes("Người mua xác nhận") && status.includes("Trả hàng")) return "Trả hàng/Hoàn tiền";
        return status;
    };

    const filteredDetails = useMemo(() => {
        if (!data) return [];
        const query = search.toLowerCase().trim();
        // Safeguard default return
        const source = data.details || [];
        if (!query) return source;
        return source.filter(order =>
            order.order_id.toLowerCase().includes(query) ||
            (order.tracking_number && order.tracking_number.toLowerCase().includes(query))
        );
    }, [data, search]);

    const filteredAds = useMemo(() => {
        if (!data) return [];
        const query = adsSearch.toLowerCase().trim();
        // Safeguard default return
        const source = data.ads_details || [];
        if (!query) return source;
        return source.filter(ad =>
            ad.normalized_name.toLowerCase().includes(query) ||
            ad.campaign_name.toLowerCase().includes(query)
        );
    }, [data, adsSearch]);

    const chartData = useMemo(() => {
        if (!data) return { revenueSeries: [], statusSeries: [] };
        const revenueMap: Record<string, number> = {};
        (data.details || []).forEach(order => {
            const dateStr = order.order_creation_date ? order.order_creation_date.substring(0, 10) : 'Unknown';
            revenueMap[dateStr] = (revenueMap[dateStr] || 0) + Math.round(order.net_revenue);
        });
        const revenueSeries = Object.keys(revenueMap).sort().map(date => ({
            date,
            "Thực Nhận": revenueMap[date]
        }));

        const statusMap: Record<string, number> = {};
        (data.details || []).forEach(order => {
            const s = formatStatus(order.order_status);
            statusMap[s] = (statusMap[s] || 0) + 1;
        });

        const statusColors: Record<string, string> = {
            'Đã giao': '#0052cc', 'Đã hoàn thành': '#0747a6',
            'Trả hàng/Hoàn tiền': '#de350b', 'Đã hủy': '#5e6c84',
            'Đang giao': '#2684ff', 'Chờ giao hàng': '#ebecf0'
        };

        const statusSeries = Object.keys(statusMap).map(status => ({
            name: status,
            value: statusMap[status],
            color: statusColors[status] || '#dfe1e6'
        }));

        return { revenueSeries, statusSeries };
    }, [data]);

    if (!data) return <div className="min-h-screen flex items-center justify-center bg-gray-50"><p className="text-gray-500 font-medium">Đang phân tích dữ liệu...</p></div>;

    const handleViewOrder = (order: GroupedOrder) => {
        setSelectedOrder(order);
        openOrder();
    };

    const handleViewProduct = (ad: AdsDetail) => {
        setSelectedProduct(ad);
        openProduct();
    };

    const paginatedDetails = filteredDetails.slice((activePage - 1) * itemsPerPage, activePage * itemsPerPage);
    const paginatedAds = filteredAds.slice((activePage - 1) * itemsPerPage, activePage * itemsPerPage);

    const margin = data.total_revenue > 0 ? Math.round(((data.gross_profit || data.net_revenue) / data.total_revenue) * 100) : 0;
    const feeRatio = data.total_revenue > 0 ? Math.round((data.total_fees / data.total_revenue) * 100) : 0;
    const adsRatio = data.total_revenue > 0 ? Math.round((data.total_ads_expense / data.total_revenue) * 100) : 0;
    const costRatio = data.total_revenue > 0 ? Math.round((data.total_cost / data.total_revenue) * 100) : 0;

    return (
        <div className="min-h-screen bg-gray-50">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                {/* Header */}
                <div className="flex flex-col md:flex-row md:items-center md:justify-between mb-8">
                    <div className="flex flex-col gap-1">
                        <div className="flex items-center gap-3">
                            <h1 className="text-2xl font-bold text-gray-900 tracking-tight">{data.shop_name}</h1>
                            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                                Live Analysis
                            </span>
                        </div>
                        <p className="text-xs font-bold text-gray-500 uppercase tracking-wide">
                            SHOPEE AUTOMATION • TRANSIENT REPORT
                        </p>
                    </div>

                </div>

                {/* Stats Grid */}
                <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-5 mb-8">
                    {[
                        { label: 'Doanh Thu Tổng', value: data.total_revenue, sub: `${data.total_orders} đơn hàng`, icon: IconCoin, color: 'bg-blue-500', trend: 'neutral' },
                        { label: 'Chi Phí Sàn', value: -data.total_fees, sub: `${feeRatio}% doanh thu`, icon: IconTrendingDown, color: 'bg-orange-500', trend: 'down' },
                        { label: 'Phí Quảng Cáo', value: -data.total_ads_expense, sub: `${adsRatio}% doanh thu`, icon: IconAd, color: 'bg-cyan-500', trend: 'down' },
                        { label: 'Tổng Giá Vốn', value: -data.total_cost, sub: `${costRatio}% doanh thu`, icon: IconShoppingCart, color: 'bg-gray-500', trend: 'down' },
                        { label: 'Lợi Nhuận Ròng', value: data.gross_profit ?? data.net_revenue, sub: `${margin}% tỷ suất`, icon: IconCash, color: 'bg-green-500', trend: 'up' },
                    ].map((item, idx) => (
                        <div key={idx} className="bg-white overflow-hidden shadow rounded-lg border-l-4"
                            style={{ borderLeftColor: item.trend === 'up' ? '#10B981' : 'transparent' }}>
                            <div className="p-5">
                                <div className="flex items-center justify-between">
                                    <div className="w-full">
                                        <dl>
                                            <dt className="text-xs font-bold text-gray-500 uppercase tracking-wider truncate">
                                                {item.label}
                                            </dt>
                                            <dd>
                                                <div className="text-lg font-bold text-gray-900">
                                                    {Math.round(item.value).toLocaleString()} đ
                                                </div>
                                            </dd>
                                        </dl>
                                    </div>
                                </div>
                                <div className="mt-2">
                                    <div className="text-xs font-medium text-gray-500">
                                        {item.sub}
                                    </div>
                                </div>
                            </div>
                        </div>
                    ))}
                </div>

                {/* Main Content Tabs */}
                <div>
                    <Tabs defaultValue="orders" variant="pills" radius="md" color="dark">
                        <Tabs.List className="mb-6 space-x-4 border-b border-gray-200 pb-2">
                            <Tabs.Tab value="orders" leftSection={<IconShoppingCart size={16} />} className="font-bold">
                                ĐƠN HÀNG
                            </Tabs.Tab>
                            <Tabs.Tab value="ads" leftSection={<IconChartBar size={16} />} className="font-bold">
                                QUẢNG CÁO
                            </Tabs.Tab>
                            <Tabs.Tab value="costs" leftSection={<IconCoin size={16} />} className="font-bold">
                                CẤU HÌNH GIÁ VỐN
                            </Tabs.Tab>
                        </Tabs.List>

                        <Tabs.Panel value="orders">
                            {/* ... (Orders content omitted for brevity, keeping existing structure) ... */}
                            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 mb-8">
                                <div className="lg:col-span-2 bg-white p-6 shadow rounded-lg min-w-0">
                                    <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">Biểu đồ Thực Nhận</h3>
                                    <div style={{ width: '100%', height: 300, minHeight: 300 }}>
                                        <AreaChart h={300} data={chartData.revenueSeries} dataKey="date" series={[{ name: 'Thực Nhận', color: 'blue.6' }]} curveType="step" withTooltip gridAxis="xy" />
                                    </div>
                                </div>
                                <div className="lg:col-span-1 bg-white p-6 shadow rounded-lg min-w-0">
                                    <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-4">Trạng Thái Xử Lý</h3>
                                    <div className="relative" style={{ width: '100%', height: 220, minHeight: 220 }}>
                                        <DonutChart size={200} thickness={25} data={chartData.statusSeries} withTooltip mx="auto" strokeWidth={0} />
                                        <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                                            <span className="text-3xl font-bold text-gray-900">{data.total_orders}</span>
                                            <span className="text-xs font-bold text-gray-500 uppercase">TỔNG ĐƠN</span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Orders Table */}
                            <div className="bg-white shadow rounded-lg overflow-hidden">
                                <div className="px-6 py-5 border-b border-gray-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                                    <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider">Sổ lệnh chi tiết</h3>
                                    <div className="w-full sm:w-80">
                                        <TextInput
                                            placeholder="Tìm mã đơn / vận đơn..."
                                            value={search}
                                            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
                                            leftSection={<IconSearch size={14} />}
                                            radius="md"
                                            size="xs"
                                        />
                                    </div>
                                </div>

                                {/* UX Hint */}
                                <div className="px-6 py-2 bg-blue-50 border-b border-blue-100 flex items-center gap-2">
                                    <IconInfoCircle size={14} className="text-blue-600" />
                                    <span className="text-xs text-blue-600">
                                        Mẹo: Nhấn vào dòng để xem chi tiết chi phí và lợi nhuận sản phẩm.
                                    </span>
                                </div>
                                <div className="overflow-x-auto">
                                    <table className="min-w-full divide-y divide-gray-200">
                                        <thead className="bg-gray-50">
                                            <tr>
                                                <th scope="col" className="px-6 py-3 text-left text-xs font-bold text-gray-500 uppercase tracking-wider w-[25%]">Mã giao dịch</th>
                                                <th scope="col" className="px-6 py-3 text-left text-xs font-bold text-gray-500 uppercase tracking-wider w-[15%]">Tình trạng</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[15%]">Doanh thu</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[15%]">Phí sàn</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[15%]">Giá vốn</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[15%]">Lợi nhuận</th>
                                            </tr>
                                        </thead>
                                        <tbody className="bg-white divide-y divide-gray-200">
                                            {paginatedDetails.map((o) => (
                                                <tr key={o.order_id} onClick={() => handleViewOrder(o)} className="hover:bg-gray-50 cursor-pointer transition-colors">
                                                    <td className="px-6 py-4 whitespace-nowrap">
                                                        <div className="text-sm font-bold text-blue-600">{o.order_id}</div>
                                                        <div className="text-xs font-medium text-gray-500">{o.tracking_number || '--'}</div>
                                                    </td>
                                                    <td className="px-6 py-4 whitespace-nowrap">
                                                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                                                            {formatStatus(o.order_status)}
                                                        </span>
                                                    </td>
                                                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium text-gray-900">
                                                        {Math.round(o.total_revenue).toLocaleString()}
                                                    </td>
                                                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium text-red-600">
                                                        -{Math.round(o.total_fees).toLocaleString()}
                                                    </td>
                                                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium text-gray-500">
                                                        -{Math.round(o.total_cost || 0).toLocaleString()}
                                                    </td>
                                                    <td className={`px-6 py-4 whitespace-nowrap text-right text-sm font-bold ${(o.profit || 0) > 0 ? 'text-green-600' : 'text-red-600'}`}>
                                                        {Math.round(o.profit || 0).toLocaleString()}
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                                <div className="bg-gray-50 px-6 py-4 border-t border-gray-200 flex items-center justify-center">
                                    <Pagination total={Math.ceil(filteredDetails.length / itemsPerPage)} value={activePage} onChange={setPage} color="blue" size="sm" radius="md" />
                                </div>
                            </div>
                        </Tabs.Panel>

                        <Tabs.Panel value="ads">
                            {/* Ads Table */}
                            <div className="bg-white shadow rounded-lg overflow-hidden">
                                <div className="px-6 py-5 border-b border-gray-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                                    <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider">Hiệu quả quảng cáo</h3>
                                    <div className="w-full sm:w-80">
                                        <TextInput
                                            placeholder="Lọc theo tên sản phẩm..."
                                            value={adsSearch}
                                            onChange={(e) => { setAdsSearch(e.target.value); setPage(1); }}
                                            leftSection={<IconSearch size={14} />}
                                            radius="md"
                                            size="xs"
                                        />
                                    </div>
                                </div>
                                {/* UX Hint */}
                                <div className="px-6 py-2 bg-blue-50 border-b border-blue-100 flex items-center gap-2">
                                    <IconInfoCircle size={14} className="text-blue-600" />
                                    <span className="text-xs text-blue-600">
                                        Mẹo: Nhấn vào chiến dịch để xem phân tích hiệu quả chi tiết.
                                    </span>
                                </div>
                                <div className="overflow-x-auto">
                                    <table className="min-w-full divide-y divide-gray-200">
                                        <thead className="bg-gray-50">
                                            <tr>
                                                <th scope="col" className="px-6 py-3 text-left text-xs font-bold text-gray-500 uppercase tracking-wider w-[25%]">Chiến dịch</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[10%]">Doanh thu</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[15%]">Phí sàn</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[15%]">Phí Ads</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[15%]">Giá vốn</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[15%]">Lợi nhuận</th>
                                            </tr>
                                        </thead>
                                        <tbody className="bg-white divide-y divide-gray-200">
                                            {paginatedAds.map((ad, idx) => (
                                                <tr key={idx} onClick={() => handleViewProduct(ad)} className="hover:bg-gray-50 cursor-pointer transition-colors">
                                                    <td className="px-6 py-4 whitespace-nowrap">
                                                        <div className="text-sm font-bold text-gray-900 truncate max-w-xs">{ad.campaign_name}</div>
                                                    </td>
                                                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium text-gray-900">
                                                        {Math.round(ad.product_revenue).toLocaleString()}
                                                    </td>
                                                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium text-orange-600">
                                                        <div className="font-bold">-{Math.round(ad.product_fees).toLocaleString()}</div>
                                                        <div className="text-xs text-gray-500">{ad.product_revenue > 0 ? ((ad.product_fees / ad.product_revenue) * 100).toFixed(1) : 0}%</div>
                                                    </td>
                                                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium text-purple-600">
                                                        <div className="font-bold">-{Math.round(ad.expense).toLocaleString()}</div>
                                                        <div className="text-xs text-gray-500">{ad.product_revenue > 0 ? ((ad.expense / ad.product_revenue) * 100).toFixed(1) : 0}%</div>
                                                    </td>
                                                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium text-gray-500">
                                                        -{Math.round(ad.product_revenue - ad.product_fees - ad.expense - ad.product_net).toLocaleString()}
                                                    </td>
                                                    <td className={`px-6 py-4 whitespace-nowrap text-right text-sm font-bold ${ad.product_net > 0 ? 'text-green-600' : 'text-red-600'}`}>
                                                        {Math.round(ad.product_net).toLocaleString()}
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                                <div className="bg-gray-50 px-6 py-4 border-t border-gray-200 flex items-center justify-center">
                                    <Pagination total={Math.ceil(filteredAds.length / itemsPerPage)} value={activePage} onChange={setPage} color="blue" size="sm" radius="md" />
                                </div>
                            </div>
                        </Tabs.Panel>

                        <Tabs.Panel value="costs">
                            <div className="bg-white shadow rounded-lg overflow-hidden">
                                <div className="px-6 py-5 border-b border-gray-200 flex justify-between items-center">
                                    <div>
                                        <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider">Danh sách sản phẩm & Giá vốn</h3>
                                        <p className="text-xs text-gray-500 mt-1">Nhập giá vốn (VNĐ) vào ô bên phải và nhấn ra ngoài để lưu.</p>
                                    </div>
                                    <div className="flex gap-2">
                                        <input
                                            type="file"
                                            ref={fileInputRef}
                                            className="hidden"
                                            accept=".json"
                                            onChange={handleImportCosts}
                                        />
                                        <Button
                                            variant="outline"
                                            color="blue"
                                            leftSection={<IconDownload size={14} />}
                                            onClick={handleExportCosts}
                                        >
                                            Backup Giá Vốn (JSON)
                                        </Button>
                                        <Button
                                            leftSection={<IconUpload size={16} />}
                                            variant="filled"
                                            size="xs"
                                            color="blue"
                                            onClick={() => fileInputRef.current?.click()}
                                        >
                                            Import
                                        </Button>
                                    </div>
                                </div>
                                <div className="overflow-x-auto">
                                    <table className="min-w-full divide-y divide-gray-200">
                                        <thead className="bg-gray-50">
                                            <tr>
                                                <th scope="col" className="px-6 py-3 text-left text-xs font-bold text-gray-500 uppercase tracking-wider w-[40%]">Tên sản phẩm</th>
                                                <th scope="col" className="px-6 py-3 text-left text-xs font-bold text-gray-500 uppercase tracking-wider w-[30%]">Phân loại</th>
                                                <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-gray-500 uppercase tracking-wider w-[30%]">Giá vốn (VNĐ)</th>
                                            </tr>
                                        </thead>
                                        <tbody className="bg-white divide-y divide-gray-200">
                                            {products.length === 0 ? (
                                                <tr>
                                                    <td colSpan={3} className="px-6 py-4 text-center text-sm text-gray-500">Chưa có dữ liệu sản phẩm. Vui lòng tải lên báo cáo trước.</td>
                                                </tr>
                                            ) : products.map((p, idx) => (
                                                <tr key={`${p.product_name}_${p.variation_name || 'null'}_${p.cost}`} className="hover:bg-gray-50">
                                                    <td className="px-6 py-4">
                                                        <div className="text-sm font-medium text-gray-900 max-w-md truncate">{p.product_name}</div>
                                                    </td>
                                                    <td className="px-6 py-4">
                                                        <div className="text-sm text-gray-500 max-w-xs truncate">{p.variation_name || "---"}</div>
                                                    </td>
                                                    <td className="px-6 py-4 text-right">
                                                        <NumberInput
                                                            defaultValue={p.cost}
                                                            onBlur={(e) => {
                                                                const rawValue = parseFloat(e.target.value.replace(/,/g, ''));
                                                                if (!isNaN(rawValue) && rawValue !== p.cost) {
                                                                    handleUpdateCost(p.product_name, p.variation_name, rawValue);
                                                                }
                                                            }}
                                                            thousandSeparator=","
                                                            hideControls
                                                            min={0}
                                                            classNames={{ input: 'text-right' }}
                                                            styles={{ input: { width: '150px', marginLeft: 'auto' } }}
                                                        />
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        </Tabs.Panel>
                    </Tabs>
                </div>
            </div>

            {/* Order Detail Modal */}
            <Modal opened={orderOpened} onClose={closeOrder} title={<span className="font-bold text-sm uppercase text-gray-900">Chi tiết đơn hàng</span>} centered radius="lg" size="70%" padding="xl">
                {selectedOrder && (
                    <div className="flex flex-col gap-6">
                        {/* Summary Header */}
                        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 bg-gray-50 p-4 rounded-lg border border-gray-200">
                            <div>
                                <div className="text-xs font-bold text-gray-500 uppercase">Mã đơn hàng</div>
                                <div className="text-sm font-bold text-blue-600 break-all">{selectedOrder.order_id}</div>
                                <div className="text-xs text-gray-500 mt-1">Mã vận đơn: {selectedOrder.tracking_number || '--'}</div>
                            </div>
                            <div>
                                <div className="text-xs font-bold text-gray-500 uppercase">Doanh thu</div>
                                <div className="text-lg font-bold text-gray-900">{Math.round(selectedOrder.total_revenue).toLocaleString()} đ</div>
                            </div>
                            <div>
                                <div className="text-xs font-bold text-gray-500 uppercase">Chi phí (Vốn + Sàn)</div>
                                <div className="text-lg font-bold text-red-600">-{Math.round((selectedOrder.total_cost || 0) + selectedOrder.total_fees).toLocaleString()} đ</div>
                                <div className="text-xs text-gray-500 mt-1">Sàn: {Math.round(selectedOrder.total_fees).toLocaleString()} | Vốn: {Math.round(selectedOrder.total_cost || 0).toLocaleString()}</div>
                            </div>
                            <div>
                                <div className="text-xs font-bold text-gray-500 uppercase">Lợi nhuận ròng</div>
                                <div className={`text-2xl font-bold ${(selectedOrder.profit || 0) > 0 ? 'text-green-600' : 'text-red-600'}`}>
                                    {Math.round(selectedOrder.profit || 0).toLocaleString()} đ
                                </div>
                            </div>
                        </div>

                        {/* Detail Table */}
                        <div className="border border-gray-200 rounded-lg overflow-hidden">
                            <table className="min-w-full divide-y divide-gray-200">
                                <thead className="bg-gray-50">
                                    <tr>
                                        <th className="px-4 py-3 text-left text-xs font-bold text-gray-500 uppercase w-[35%]">Sản phẩm</th>
                                        <th className="px-4 py-3 text-right text-xs font-bold text-gray-500 uppercase w-[15%]">Giá vốn</th>
                                        <th className="px-4 py-3 text-right text-xs font-bold text-gray-500 uppercase w-[15%]">Phí sàn (Allocated)</th>
                                        <th className="px-4 py-3 text-right text-xs font-bold text-gray-500 uppercase w-[15%]">Tổng tiền</th>
                                        <th className="px-4 py-3 text-right text-xs font-bold text-gray-500 uppercase w-[20%]">Lợi nhuận</th>
                                    </tr>
                                </thead>
                                <tbody className="bg-white divide-y divide-gray-200">
                                    {selectedOrder.items.map((i, idx) => (
                                        <tr key={idx}>
                                            <td className="px-4 py-3">
                                                <div className="text-sm font-medium text-gray-900 line-clamp-2">{i.product_name}</div>
                                                {i.variation_name && <div className="text-xs text-gray-500 mt-0.5">{i.variation_name}</div>}
                                                <div className="text-xs text-gray-400 mt-1">{i.quantity} x {Math.round(i.deal_price).toLocaleString()} đ</div>
                                            </td>
                                            <td className="px-4 py-3 text-right text-sm font-medium text-gray-500">
                                                -{Math.round(i.item_cost || 0).toLocaleString()}
                                            </td>
                                            <td className="px-4 py-3 text-right text-sm font-medium text-red-500">
                                                -{Math.round(i.allocated_fee || 0).toLocaleString()}
                                            </td>
                                            <td className="px-4 py-3 text-right text-sm font-bold text-gray-900">
                                                {Math.round(i.item_total).toLocaleString()}
                                            </td>
                                            <td className={`px-4 py-3 text-right text-sm font-bold ${(i.net_profit || 0) > 0 ? 'text-green-600' : 'text-red-600'}`}>
                                                {Math.round(i.net_profit || 0).toLocaleString()}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                )}
            </Modal>

            {/* Product Detail Modal */}
            <Modal opened={productOpened} onClose={closeProduct} title={<span className="font-bold text-sm uppercase text-gray-900">Chi tiết Hiệu quả</span>} centered radius="lg" size="70%" padding="xl">
                {selectedProduct && (
                    <div className="flex flex-col gap-6">
                        {/* Summary Header */}
                        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 bg-gray-50 p-4 rounded-lg border border-gray-200">
                            <div>
                                <div className="text-xs font-bold text-gray-500 uppercase">Chiến dịch</div>
                                <div className="text-sm font-bold text-blue-600 break-words">{selectedProduct.campaign_name}</div>
                                <div className="text-xs text-gray-500 mt-1 line-clamp-1">{selectedProduct.normalized_name}</div>
                            </div>
                            <div>
                                <div className="text-xs font-bold text-gray-500 uppercase">Doanh thu</div>
                                <div className="text-lg font-bold text-gray-900">{Math.round(selectedProduct.product_revenue).toLocaleString()} đ</div>
                                <div className="text-xs text-gray-500 mt-1">Đã bán: {selectedProduct.quantity_sold} | Giá TB: {Math.round(selectedProduct.avg_price).toLocaleString()}</div>
                            </div>
                            <div>
                                <div className="text-xs font-bold text-gray-500 uppercase">Chi phí (Ads + Sàn + Vốn)</div>
                                <div className="text-lg font-bold text-red-600">-{Math.round(selectedProduct.product_fees + selectedProduct.expense + (selectedProduct.product_revenue - selectedProduct.product_fees - selectedProduct.expense - selectedProduct.product_net)).toLocaleString()} đ</div>
                                <div className="text-xs text-gray-500 mt-1">
                                    Ads: {Math.round(selectedProduct.expense).toLocaleString()} | Sàn: {Math.round(selectedProduct.product_fees).toLocaleString()}
                                </div>
                            </div>
                            <div>
                                <div className="text-xs font-bold text-gray-500 uppercase">Lợi nhuận ròng</div>
                                <div className={`text-2xl font-bold ${(selectedProduct.product_net || 0) > 0 ? 'text-green-600' : 'text-red-600'}`}>
                                    {Math.round(selectedProduct.product_net || 0).toLocaleString()} đ
                                </div>
                            </div>
                        </div>

                        <div className="relative">
                            <div className="absolute inset-0 flex items-center" aria-hidden="true">
                                <div className="w-full border-t border-gray-200"></div>
                            </div>
                            <div className="relative flex justify-center">
                                <span className="px-2 bg-white text-xs font-bold text-gray-500 uppercase tracking-wider">Chỉ số Hiển thị</span>
                            </div>
                        </div>

                        <div className="grid grid-cols-3 gap-4 text-center">
                            <div>
                                <div className="text-xl font-bold text-gray-900">{selectedProduct.impressions.toLocaleString()}</div>
                                <div className="text-xs font-bold text-gray-500 uppercase mt-1">Lượt xem</div>
                            </div>
                            <div>
                                <div className="text-xl font-bold text-gray-900">{selectedProduct.clicks.toLocaleString()}</div>
                                <div className="text-xs font-bold text-gray-500 uppercase mt-1">Lượt click</div>
                            </div>
                            <div>
                                <div className="text-xl font-bold text-gray-900">{selectedProduct.orders_count}</div>
                                <div className="text-xs font-bold text-gray-500 uppercase mt-1">Đơn Ads</div>
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div className="bg-white border border-gray-200 p-4 rounded-lg">
                                <div className="text-xs font-bold text-gray-500 uppercase tracking-wider">Chi phí chiến dịch</div>
                                <div className="text-xl font-bold text-gray-900 mt-1">{Math.round(selectedProduct.expense).toLocaleString()} đ</div>
                            </div>
                            <div className="bg-white border border-gray-200 p-4 rounded-lg">
                                <div className="text-xs font-bold text-gray-500 uppercase tracking-wider">Chỉ số ROAS</div>
                                <div className="text-xl font-bold text-gray-900 mt-1">{(selectedProduct.expense > 0 ? selectedProduct.gmv / selectedProduct.expense : 0).toFixed(2)}x</div>
                            </div>
                        </div>
                    </div>
                )}
            </Modal>
        </div >
    );
}
