import { useState } from 'react';
import { Button, FileInput, Modal, Image } from '@mantine/core';
import { useNavigate } from 'react-router-dom';
import { useDisclosure } from '@mantine/hooks';
import { IconInfoCircle } from '@tabler/icons-react';
import { api } from '../api';

export function ImportStep() {
    const navigate = useNavigate();

    // Modals
    const [openedOrders, { open: openOrders, close: closeOrders }] = useDisclosure(false);
    const [openedAds, { open: openAds, close: closeAds }] = useDisclosure(false);

    const [orderFile, setOrderFile] = useState<File | null>(null);
    const [adsFile, setAdsFile] = useState<File | null>(null);
    const [uploading, setUploading] = useState(false);

    const handleUpload = async () => {
        if (!orderFile) return;
        setUploading(true);

        try {
            const formData = new FormData();
            formData.append('order_file', orderFile);
            if (adsFile) {
                formData.append('ads_file', adsFile);
            }

            // Call Stateless API
            const response = await api.post('/process-transient-report', formData);

            // Navigate to Report with Data in State (Transient)
            navigate('/report/transient', { state: { reportData: response.data } });

        } catch (error) {
            console.error(error);
            // @ts-ignore
            const msg = error.response?.data?.detail || error.message || "Failed to process files";
            alert(`Lỗi: ${msg}`);
        } finally {
            setUploading(false);
        }
    };

    return (
        <div className="min-h-screen bg-gray-50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
            <div className="sm:mx-auto sm:w-full sm:max-w-md">
                <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">
                    Nhập dữ liệu
                </h2>
                <p className="mt-2 text-center text-sm text-gray-600">
                    Tải lên file báo cáo từ Shopee để phân tích
                </p>
            </div>

            <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
                <div className="bg-white py-8 px-4 shadow sm:rounded-lg sm:px-10 border border-gray-200">
                    <div className="space-y-6">
                        {/* Order File Input */}
                        <div>
                            <div className="flex justify-between items-center mb-2">
                                <label className="block text-sm font-medium text-gray-700">
                                    1. Danh sách đơn hàng (Bắt buộc)
                                </label>
                                <Button
                                    variant="subtle"
                                    size="xs"
                                    leftSection={<IconInfoCircle size={14} />}
                                    onClick={openOrders}
                                >
                                    Hướng dẫn
                                </Button>
                            </div>
                            <FileInput
                                placeholder="Chọn file Excel/CSV"
                                accept=".xlsx,.csv"
                                value={orderFile}
                                onChange={setOrderFile}
                                required
                                radius="md"
                            />
                            <p className="mt-1 text-xs text-gray-500">Xuất từ Quản lý đơn hàng Shopee</p>
                        </div>

                        {/* Ads File Input */}
                        <div className="pt-4 border-t border-gray-100">
                            <div className="flex justify-between items-center mb-2">
                                <label className="block text-sm font-medium text-gray-700">
                                    2. Báo cáo Quảng cáo (Tuỳ chọn)
                                </label>
                                <Button
                                    variant="subtle"
                                    size="xs"
                                    leftSection={<IconInfoCircle size={14} />}
                                    onClick={openAds}
                                >
                                    Hướng dẫn
                                </Button>
                            </div>
                            <FileInput
                                placeholder="Chọn file CSV Quảng cáo"
                                accept=".csv"
                                value={adsFile}
                                onChange={setAdsFile}
                                radius="md"
                            />
                            <p className="mt-1 text-xs text-gray-500">Xuất từ Quảng cáo Shopee</p>
                        </div>

                        <div className="pt-4">
                            <Button
                                fullWidth
                                onClick={handleUpload}
                                loading={uploading}
                                disabled={!orderFile}
                                size="md"
                                color="green"
                                radius="md"
                            >
                                Xử lý dữ liệu
                            </Button>
                        </div>
                    </div>
                </div>
            </div>

            {/* Instruction Modals */}
            <Modal opened={openedOrders} onClose={closeOrders} title="Hướng dẫn tải Báo cáo Đơn hàng" centered size="xl">
                <a href="/instructions/orders/1.png" target="_blank" rel="noreferrer">
                    <Image src="/instructions/orders/1.png" alt="Hướng dẫn đơn hàng" radius="md" />
                </a>
                <div className="mt-2 text-center">
                    <p className="text-sm text-gray-500 italic">{"Bấm vào ảnh để xem kích thước lớn"}</p>
                    <p className="text-sm text-gray-600 font-medium mt-1">{"Truy cập Shopee Seller Center → Đơn hàng → Tất cả → Xuất"}</p>
                </div>
            </Modal>

            <Modal opened={openedAds} onClose={closeAds} title="Hướng dẫn tải Báo cáo Quảng cáo" centered size="xl">
                <a href="/instructions/ads/1.png" target="_blank" rel="noreferrer">
                    <Image src="/instructions/ads/1.png" alt="Hướng dẫn quảng cáo" radius="md" />
                </a>
                <div className="mt-2 text-center">
                    <p className="text-sm text-gray-500 italic">{"Bấm vào ảnh để xem kích thước lớn"}</p>
                    <p className="text-sm text-gray-600 font-medium mt-1">{"Truy cập Quảng cáo Shopee → Báo cáo hiệu quả → Xuất dữ liệu theo sản phẩm"}</p>
                </div>
            </Modal>
        </div>
    );
}
